"""Member-initiated account closure — what it erases, and what it must keep.

The keep half matters as much as the erase half: this runs against real
financial history, and a version that cascaded would take payment and claim
records with it.
"""
from datetime import date, datetime, timezone

import pytest

from app import models, storage
from app.domain.account_deletion import (
    _PET_MEDIA_COLUMNS,
    close_member_account,
)


@pytest.fixture
def closed_member(db, make_member):
    """A member with every personal field populated, then closed."""
    member = make_member(
        first_name="Mario",
        last_name="Garbo",
        phone="09171234567",
        address="12 Real Street, Manila",
        photo_url="https://example.test/me.jpg",
        payout_method="gcash",
        payout_account_name="Mario Garbo",
        payout_account_number="09171234567",
        payout_bank_name="BDO",
    )
    original_email = member.user.email
    close_member_account(db, member, member.user)
    db.flush()
    return member, original_email


def test_member_name_is_anonymized(closed_member):
    member, _ = closed_member
    assert (member.first_name, member.last_name) == ("Deleted", "Member")


def test_contact_details_are_cleared(closed_member):
    member, _ = closed_member
    assert (member.phone, member.address, member.photo_url) == (None, None, None)


def test_payout_details_are_cleared(closed_member):
    """Bank/GCash account data is the most sensitive thing on the row."""
    member, _ = closed_member
    assert (
        member.payout_method,
        member.payout_account_name,
        member.payout_account_number,
        member.payout_bank_name,
    ) == (None, None, None, None)


def test_login_is_deactivated(closed_member):
    member, _ = closed_member
    assert member.user.is_active is False


def test_original_email_is_released(closed_member):
    """The address must be reusable — `users.email` is unique, so leaving it in
    place would permanently bar the person from signing up again."""
    member, original_email = closed_member
    assert member.user.email != original_email


def test_rewritten_email_cannot_resolve(closed_member):
    """RFC 2606 reserves `.invalid`, so nothing can be mailed here by accident."""
    member, _ = closed_member
    assert member.user.email.endswith("@deleted.metropaws.invalid")


def test_password_hash_is_unusable(closed_member):
    member, _ = closed_member
    assert member.user.password_hash == "!account-deleted"


def test_two_closed_accounts_do_not_collide(db, make_member):
    """The rewritten address embeds the user id, so a second closure on the same
    database cannot trip the unique index on users.email."""
    first, second = make_member(), make_member()
    close_member_account(db, first, first.user)
    close_member_account(db, second, second.user)
    db.flush()
    assert first.user.email != second.user.email


def test_pet_name_is_anonymized(db, make_member, make_pet):
    member = make_member()
    pet = make_pet(member, name="Bantay", notes="Allergic to chicken")
    close_member_account(db, member, member.user)
    db.flush()
    assert pet.name == "Pet"


def test_pet_notes_and_media_are_cleared(db, make_member, make_pet):
    member = make_member()
    pet = make_pet(
        member,
        notes="Allergic to chicken",
        photo_url="https://example.test/pet.jpg",
        vax_card_url="https://example.test/vax.pdf",
    )
    close_member_account(db, member, member.user)
    db.flush()
    assert (pet.notes, pet.photo_url, pet.vax_card_url) == (None, None, None)


def test_pet_clinical_facts_are_retained(db, make_member, make_pet):
    """Breed and birth date identify no person and are what keeps a retained
    claim legible to an auditor."""
    member = make_member()
    # breed/birth_year come from the fixture's own defaults — make_pet sets them
    # positionally, so passing them again is a duplicate keyword.
    pet = make_pet(member)
    close_member_account(db, member, member.user)
    db.flush()
    assert (pet.breed, pet.birth_year) == ("Aspin", 2020)


def test_pet_row_survives(db, make_member, make_pet):
    """reimbursements.pet_id is NOT NULL — deleting pets would orphan claims."""
    member = make_member()
    make_pet(member)
    close_member_account(db, member, member.user)
    db.flush()
    remaining = db.query(models.Pet).filter(models.Pet.member_id == member.id).count()
    assert remaining == 1


def test_claim_history_survives(db, make_member, make_pet, make_service_type, make_claim):
    """BIR retention and Agreement §21 — the money trail outlives the account."""
    member = make_member()
    pet = make_pet(member)
    claim = make_claim(
        pet,
        make_service_type("Check-up"),
        models.ReimbursementStatus.paid,
        claimed_centavos=150_000,
        approved_centavos=150_000,
        service_date=date(2026, 6, 1),
    )
    close_member_account(db, member, member.user)
    db.flush()
    assert db.query(models.Reimbursement).filter_by(id=claim.id).one().approved_amount_centavos == 150_000


def test_notifications_are_deleted(db, make_member):
    """Personal content with no financial value — it goes."""
    member = make_member()
    db.add(models.Notification(member_id=member.id, title="Claim approved", body="₱1,500.00"))
    db.flush()
    close_member_account(db, member, member.user)
    db.flush()
    assert db.query(models.Notification).filter_by(member_id=member.id).count() == 0


def test_password_reset_tokens_are_deleted(db, make_member):
    """A live reset token would otherwise be a route back into a closed login."""
    member = make_member()
    db.add(
        models.PasswordResetToken(
            user_id=member.user.id,
            token="a-live-reset-token",
            expires_at=datetime(2026, 12, 31, tzinfo=timezone.utc),
        )
    )
    db.flush()
    close_member_account(db, member, member.user)
    db.flush()
    assert db.query(models.PasswordResetToken).filter_by(user_id=member.user.id).count() == 0


# ── Uploaded media ──────────────────────────────────────────────────────────
# Two bugs lived here. The columns were nulled for only photo_url and
# vax_card_url, leaving seven identity-photo slots pointing at live images --
# including photo_with_owner_url, a photograph of the member. And nothing ever
# removed the FILES, so every image stayed fetchable at its public URL.


@pytest.fixture
def local_storage(tmp_path, monkeypatch):
    """Storage backed by a scratch directory, so no network is involved."""
    monkeypatch.setattr(storage, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(storage, "BASE_URL", "http://localhost:8000")
    monkeypatch.setattr(storage, "SUPABASE_URL", "")
    monkeypatch.setattr(storage, "SUPABASE_SERVICE_KEY", "")

    def _store(subdir: str, name: str) -> str:
        folder = tmp_path / subdir
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b"image-bytes")
        return f"http://localhost:8000/uploads/{subdir}/{name}"

    return _store


def test_every_pet_media_column_is_cleared(db, make_member, make_pet, local_storage):
    """Walks the real column list, so a slot added to models.Pet and forgotten
    in _PET_MEDIA_COLUMNS fails here rather than leaking a photo in production."""
    member = make_member()
    pet = make_pet(member)
    for column in _PET_MEDIA_COLUMNS:
        setattr(pet, column, local_storage("photos", f"{column}.jpg"))
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    assert [getattr(pet, c) for c in _PET_MEDIA_COLUMNS] == [None] * len(_PET_MEDIA_COLUMNS)


def test_the_pet_image_files_are_deleted(db, make_member, make_pet, local_storage, tmp_path):
    member = make_member()
    pet = make_pet(member)
    pet.photo_url = local_storage("photos", "front-face.jpg")
    pet.photo_with_owner_url = local_storage("photos", "with-owner.jpg")
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    assert list((tmp_path / "photos").iterdir()) == []


def test_the_member_profile_photo_file_is_deleted(db, make_member, local_storage, tmp_path):
    member = make_member()
    member.photo_url = local_storage("photos", "member-face.jpg")
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    assert not (tmp_path / "photos" / "member-face.jpg").exists()


def test_reimbursement_receipts_are_NOT_deleted(
    db, make_member, make_pet, make_service_type, make_claim, local_storage, tmp_path
):
    """Receipts are financial evidence, retained under the "required by law"
    clause of Privacy Policy §5. Only member and pet media is purged."""
    member = make_member()
    pet = make_pet(member)
    claim = make_claim(
        pet,
        make_service_type("Check-up"),
        models.ReimbursementStatus.paid,
        claimed_centavos=150_000,
    )
    claim.receipt_url = local_storage("receipts", "receipt.pdf")
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    assert (tmp_path / "receipts" / "receipt.pdf").exists()
    assert claim.receipt_url is not None


def test_a_missing_file_does_not_abort_the_closure(db, make_member, make_pet, local_storage):
    """The row changes are what must happen; an unreachable file is not a
    reason to leave an account open."""
    member = make_member()
    pet = make_pet(member)
    pet.photo_url = "http://localhost:8000/uploads/photos/never-existed.jpg"
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    assert pet.photo_url is None


def test_the_summary_counts_the_files_removed(db, make_member, make_pet, local_storage):
    member = make_member()
    pet = make_pet(member)
    pet.photo_url = local_storage("photos", "a.jpg")
    pet.vax_card_url = local_storage("photos", "b.jpg")
    member.photo_url = local_storage("photos", "c.jpg")
    db.flush()

    counts = close_member_account(db, member, member.user)

    assert counts["files_removed"] == 3


def test_the_media_column_list_matches_the_model():
    """The guard that actually prevents a recurrence.

    The original bug was a hand-written list that had drifted from models.Pet.
    Walking _PET_MEDIA_COLUMNS cannot catch that — a forgotten column is simply
    absent from the walk. This reads the MODEL and fails when a url column
    exists that deletion would not clear.
    """
    on_model = {
        c.name for c in models.Pet.__table__.columns
        if c.name.endswith("_url")
    }

    assert on_model == set(_PET_MEDIA_COLUMNS), (
        "models.Pet url columns not covered by _PET_MEDIA_COLUMNS: "
        f"{sorted(on_model - set(_PET_MEDIA_COLUMNS))}"
    )


def test_paw_points_history_is_deleted(db, make_member):
    """A loyalty balance, not a financial record — and /delete-account promises
    members it goes (client decision, 2026-09-12)."""
    member = make_member()
    db.add(models.PawPointsTransaction(
        member_id=member.id,
        points=250,
        activity_type=models.PawPointsActivityType.membership_activation,
    ))
    db.flush()

    close_member_account(db, member, member.user)
    db.flush()

    remaining = (db.query(models.PawPointsTransaction)
                   .filter_by(member_id=member.id).count())
    assert remaining == 0


def test_another_members_paw_points_are_untouched(db, make_member):
    """The delete is filtered by member_id — the obvious way to get this wrong."""
    closing, bystander = make_member(), make_member()
    for m in (closing, bystander):
        db.add(models.PawPointsTransaction(
            member_id=m.id,
            points=100,
            activity_type=models.PawPointsActivityType.membership_activation,
        ))
    db.flush()

    close_member_account(db, closing, closing.user)
    db.flush()

    assert (db.query(models.PawPointsTransaction)
              .filter_by(member_id=bystander.id).count()) == 1
