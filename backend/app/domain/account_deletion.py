"""Member-initiated account closure.

Required by App Store Review Guideline 5.1.1(v): an app that lets people create
an account must let them start deleting it from inside the app. Google Play's
Data deletion policy asks for the same thing.

**This anonymizes; it does not DELETE FROM.** The shape is dictated by the
published Privacy Policy §5 (`website/app/privacy-policy/page.tsx`), which is
the commitment already made to members:

    "If you close your account, we will delete or anonymize your personal
     information within ninety (90) days, unless we are required by law to
     retain it for a longer period."

So personal identifiers go, and the money trail stays. Payments,
subscriptions, reimbursements, proofs of payment (minus screenshot and
reference) and service logs are
financial and audit records — BIR retention applies, and Agreement §21 says
termination does not clear obligations incurred before it. Every one of those
tables also carries a non-nullable FK to `members.id` (and `reimbursements`
to `pets.id`), so a real row delete would either fail or take the financial
history with it.

The member row therefore survives, stripped: it is the anchor those records
hang from, and it no longer says who the person was.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app import models, storage

logger = logging.getLogger("metropaws.account_deletion")

# RFC 2606 reserves `.invalid` as a TLD that can never resolve, so a rewritten
# address cannot collide with a real mailbox or be mailed by accident.
_DELETED_EMAIL_DOMAIN = "deleted.metropaws.invalid"

_ANONYMOUS_FIRST_NAME = "Deleted"
_ANONYMOUS_LAST_NAME = "Member"
_ANONYMOUS_PET_NAME = "Pet"


def _release_login(user: models.User) -> None:
    """Make the credentials unusable and free the email for re-registration.

    The address is REWRITTEN rather than merely deactivated. `users.email` is
    unique, so leaving it in place would permanently bar the person from
    signing up again with their own address — a worse outcome than deletion,
    and one they could not fix themselves.

    `password_hash` is set to a sentinel that is not a valid hash, so
    `verify_password` can only ever fail against it. It stays non-null because
    the column is.
    """
    user.email = f"deleted+{user.id}@{_DELETED_EMAIL_DOMAIN}"
    user.password_hash = "!account-deleted"
    user.is_active = False


# Every media column on Pet. There are NINE, not the two that were nulled when
# this shipped — the eight identity-photo slots of MP-FRM-PET-001 plus the
# vaccination card. Missing them left a supposedly anonymised pet still linked
# to `photo_with_owner_url`, which is a photograph of the member's own face.
# Anything added to models.Pet as a URL column belongs in this tuple.
_PET_MEDIA_COLUMNS = (
    "photo_url",
    "photo_full_body_url",
    "photo_with_owner_url",
    "photo_left_profile_url",
    "photo_right_profile_url",
    "photo_rear_url",
    "photo_top_url",
    "photo_with_id_card_url",
    "vax_card_url",
)


def _purge_media(owner, columns: tuple[str, ...]) -> int:
    """Delete the stored files, then null the columns that referenced them.

    In that order, and both halves: nulling alone leaves the image reachable at
    its public URL forever, which is the opposite of what closing an account is
    supposed to mean. Deletion is best-effort (see storage.delete_upload) — the
    column is cleared either way, because a file we could not reach is not a
    reason to keep pointing at it.
    """
    removed = 0
    for column in columns:
        url = getattr(owner, column, None)
        if not url:
            continue
        if storage.delete_upload(url):
            removed += 1
        setattr(owner, column, None)
    return removed


def _anonymize_member(member: models.Member) -> int:
    """Strip every personal identifier from the member row, keep the row."""
    member.first_name = _ANONYMOUS_FIRST_NAME
    member.last_name = _ANONYMOUS_LAST_NAME
    member.phone = None
    member.address = None
    files_removed = _purge_media(member, ("photo_url",))
    # Payout details are bank/GCash account data — the most sensitive fields on
    # the row, and useless once nothing can be paid out.
    member.payout_method = None
    member.payout_account_name = None
    member.payout_account_number = None
    member.payout_bank_name = None
    return files_removed


def _anonymize_pets(db: Session, member_id: str) -> tuple[int, int]:
    """Blank pet names and notes, and remove every uploaded image.

    Pets are not deleted: `reimbursements.pet_id` is NOT NULL, so removing a pet
    would orphan or destroy claim history. Breed, species and birth date stay —
    they identify no person, and they are what makes a retained claim legible
    to an auditor.

    Returns (pets touched, files removed).
    """
    pets = db.query(models.Pet).filter(models.Pet.member_id == member_id).all()
    files_removed = 0
    for pet in pets:
        pet.name = _ANONYMOUS_PET_NAME
        pet.notes = None
        files_removed += _purge_media(pet, _PET_MEDIA_COLUMNS)
    return len(pets), files_removed


# Shown to an admin who opens a proof the member withdrew by closing the account.
ACCOUNT_CLOSED_PROOF_REASON = "The member closed their account before this was checked."


def _scrub_payment_proofs(db: Session, member_id: str) -> int:
    """Keep each proof of payment as a record, without what identifies the payer.

    The screenshot (a bank or e-wallet confirmation, often showing a name and
    number) is deleted from storage and the reference number is cleared. The
    amount, plan and dates stay: they are the payment record. A proof still
    waiting for an admin is rejected, so it leaves the review queue — there is
    no member left to activate a plan for.

    Returns the number of files removed.
    """
    proofs = (
        db.query(models.PaymentProofSubmission)
        .filter(models.PaymentProofSubmission.member_id == member_id)
        .all()
    )
    files_removed = 0
    for proof in proofs:
        files_removed += _purge_media(proof, ("screenshot_url",))
        proof.reference_number = None
        if proof.status == models.PaymentProofStatus.pending:
            proof.status = models.PaymentProofStatus.rejected
            proof.rejection_reason = ACCOUNT_CLOSED_PROOF_REASON
            proof.reviewed_at = datetime.now(timezone.utc)
    return files_removed


def _purge_personal_only_rows(db: Session, member_id: str, user_id: str) -> dict[str, int]:
    """Delete the tables that hold personal content and no financial record."""
    notifications = (
        db.query(models.Notification)
        .filter(models.Notification.member_id == member_id)
        .delete(synchronize_session=False)
    )
    reset_tokens = (
        db.query(models.PasswordResetToken)
        .filter(models.PasswordResetToken.user_id == user_id)
        .delete(synchronize_session=False)
    )
    # PawPoints are a loyalty balance, not a financial record: nothing is owed
    # once the membership ends, redemption does not exist, and no table has a
    # foreign key onto these rows. The published /delete-account page lists
    # "Paw Points history" among what is deleted, and this is what keeps that
    # promise true (client decision, 2026-09-12).
    paw_points = (
        db.query(models.PawPointsTransaction)
        .filter(models.PawPointsTransaction.member_id == member_id)
        .delete(synchronize_session=False)
    )
    return {
        "notifications": notifications,
        "password_reset_tokens": reset_tokens,
        "paw_points_transactions": paw_points,
    }


def close_member_account(db: Session, member: models.Member, user: models.User) -> dict:
    """Anonymize a member and revoke their login, in one transaction.

    Returns a summary for the audit log. The caller commits.
    """
    member_id = member.id
    counts = _purge_personal_only_rows(db, member_id, user.id)
    pets, pet_files = _anonymize_pets(db, member_id)
    counts["pets_anonymized"] = pets
    proof_files = _scrub_payment_proofs(db, member_id)
    counts["files_removed"] = pet_files + proof_files + _anonymize_member(member)
    _release_login(user)

    # Logged without the email — the point of the operation is that the address
    # stops being associated with this id.
    logger.info(
        "account closed member_id=%s user_id=%s pets=%s files=%s notifications=%s "
        "reset_tokens=%s paw_points=%s",
        member_id,
        user.id,
        counts["pets_anonymized"],
        counts["files_removed"],
        counts["notifications"],
        counts["password_reset_tokens"],
        counts["paw_points_transactions"],
    )
    return counts
