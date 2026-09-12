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
subscriptions, reimbursements, service logs and PawPoints ledger rows are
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

from sqlalchemy.orm import Session

from app import models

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


def _anonymize_member(member: models.Member) -> None:
    """Strip every personal identifier from the member row, keep the row."""
    member.first_name = _ANONYMOUS_FIRST_NAME
    member.last_name = _ANONYMOUS_LAST_NAME
    member.phone = None
    member.address = None
    member.photo_url = None
    # Payout details are bank/GCash account data — the most sensitive fields on
    # the row, and useless once nothing can be paid out.
    member.payout_method = None
    member.payout_account_name = None
    member.payout_account_number = None
    member.payout_bank_name = None


def _anonymize_pets(db: Session, member_id: str) -> int:
    """Blank pet names, notes and uploaded media.

    Pets are not deleted: `reimbursements.pet_id` is NOT NULL, so removing a pet
    would orphan or destroy claim history. Breed, species and birth date stay —
    they identify no person, and they are what makes a retained claim legible
    to an auditor.
    """
    pets = db.query(models.Pet).filter(models.Pet.member_id == member_id).all()
    for pet in pets:
        pet.name = _ANONYMOUS_PET_NAME
        pet.notes = None
        pet.photo_url = None
        pet.vax_card_url = None
    return len(pets)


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
    return {"notifications": notifications, "password_reset_tokens": reset_tokens}


def close_member_account(db: Session, member: models.Member, user: models.User) -> dict:
    """Anonymize a member and revoke their login, in one transaction.

    Returns a summary for the audit log. The caller commits.
    """
    member_id = member.id
    counts = _purge_personal_only_rows(db, member_id, user.id)
    counts["pets_anonymized"] = _anonymize_pets(db, member_id)
    _anonymize_member(member)
    _release_login(user)

    # Logged without the email — the point of the operation is that the address
    # stops being associated with this id.
    logger.info(
        "account closed member_id=%s user_id=%s pets=%s notifications=%s reset_tokens=%s",
        member_id,
        user.id,
        counts["pets_anonymized"],
        counts["notifications"],
        counts["password_reset_tokens"],
    )
    return counts
