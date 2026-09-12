"""Member-initiated account closure — what it erases, and what it must keep.

The keep half matters as much as the erase half: this runs against real
financial history, and a version that cascaded would take payment and claim
records with it.
"""
from datetime import date, datetime, timezone

import pytest

from app import models
from app.domain.account_deletion import close_member_account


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
