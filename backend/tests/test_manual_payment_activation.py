"""Plans paid for outside the app — the only way to a plan while online payment is off.

Switching online payment off used to turn the member's own activate-plan call
into a free grant. Now a member can never grant themselves a plan: an admin
activates it after collecting the money, and that activation is recorded as a
Payment so the money can be traced.
"""
import pytest

from app import auth as auth_utils
from app import models
from app.routers.settings import (
    CONTACT_FOR_PAYMENT_MESSAGE,
    MANUAL_PAYMENT_MESSAGE,
    PAYMENTS_ENABLED_KEY,
)

PLAN_PRICE = 2999
HIGHER_PLAN_PRICE = 4999
REFERENCE = "GOTYME-123456"


def _headers(user: models.User) -> dict:
    token = auth_utils.create_access_token({"sub": user.id, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(db):
    user = models.User(email="admin@example.test", password_hash="x", role=models.UserRole.admin)
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def member(make_member):
    return make_member()


@pytest.fixture
def pet(make_pet, member):
    return make_pet(member)


@pytest.fixture
def plan(make_plan):
    return make_plan(PLAN_PRICE)


@pytest.fixture
def payments_off(set_app_setting):
    set_app_setting(PAYMENTS_ENABLED_KEY, "false")


def _activate_as_admin(client, admin, pet, plan, reference=REFERENCE):
    return client.post(
        f"/admin/members/{pet.member_id}/pets/{pet.id}/activate-plan",
        json={"plan_id": plan.id, "payment_reference": reference},
        headers=_headers(admin),
    )


def _activate_as_member(client, member, pet, plan):
    return client.post(
        f"/pets/{pet.id}/activate-plan",
        json={"plan_id": plan.id},
        headers=_headers(member.user),
    )


# --- The member can never grant their own plan ---


def test_member_cannot_activate_a_plan_while_payments_are_off(client, db, member, pet, plan, payments_off):
    response = _activate_as_member(client, member, pet, plan)

    assert response.status_code == 403
    assert response.json()["detail"] == CONTACT_FOR_PAYMENT_MESSAGE
    db.refresh(pet)
    assert pet.plan_id is None


def test_member_is_sent_to_checkout_while_payments_are_on(client, db, member, pet, plan):
    response = _activate_as_member(client, member, pet, plan)

    assert response.status_code == 402
    db.refresh(pet)
    assert pet.plan_id is None


@pytest.mark.parametrize("message", [MANUAL_PAYMENT_MESSAGE, CONTACT_FOR_PAYMENT_MESSAGE])
def test_the_refusal_avoids_words_the_app_would_rewrite(message):
    """The app replaces any message mentioning these with a generic one."""
    rewritten_by_app = ("paymongo", "secret", "not set", "provider", "config", "environment")

    assert not any(word in message.lower() for word in rewritten_by_app)


def test_checkout_tells_the_member_how_to_pay_while_payments_are_off(client, member, pet, plan, payments_off):
    response = client.post(
        "/payments/checkout",
        json={"plan_id": plan.id, "pet_id": pet.id},
        headers=_headers(member.user),
    )

    assert response.status_code == 400
    assert response.json()["detail"] == CONTACT_FOR_PAYMENT_MESSAGE


# --- The admin activates after collecting the money ---


def test_admin_activation_grants_the_plan(client, db, admin, pet, plan, payments_off):
    response = _activate_as_admin(client, admin, pet, plan)

    assert response.status_code == 201
    db.refresh(pet)
    assert pet.plan_id == plan.id
    assert pet.plan_activated_at is not None


def test_admin_activation_records_a_paid_manual_payment(client, db, admin, pet, plan):
    payment_id = _activate_as_admin(client, admin, pet, plan).json()["id"]

    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).one()
    assert payment.provider == models.MANUAL_PAYMENT_PROVIDER
    assert payment.status == models.PaymentStatus.paid
    assert payment.amount_php == PLAN_PRICE
    assert payment.provider_payment_id == REFERENCE
    assert payment.pet_id == pet.id


def test_admin_activation_charges_the_server_price_with_pack_discount(
    client, db, admin, make_plan, make_pet, member, days_ago
):
    """A second pet on a cheaper plan gets the same Pack Discount checkout would give."""
    anchor_plan = make_plan(HIGHER_PLAN_PRICE)
    make_pet(member, plan_id=anchor_plan.id, plan_type=anchor_plan.name, plan_activated_at=days_ago(10))
    cheaper_plan = make_plan(PLAN_PRICE)
    second_pet = make_pet(member)

    payment_id = _activate_as_admin(client, admin, second_pet, cheaper_plan).json()["id"]

    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).one()
    assert payment.discount_php > 0
    assert payment.amount_php + payment.discount_php == PLAN_PRICE


def test_admin_activation_awards_pawpoints_once(client, db, admin, pet, plan, member):
    payment_id = _activate_as_admin(client, admin, pet, plan).json()["id"]

    awards = (
        db.query(models.PawPointsTransaction)
        .filter(models.PawPointsTransaction.member_id == member.id)
        .all()
    )
    assert [award.reference_id for award in awards] == [payment_id]


def test_admin_activation_follows_the_upgrade_rules(client, db, admin, pet, plan, days_ago):
    """The same plan mid-term is blocked for an admin exactly as for checkout."""
    pet.plan_id, pet.plan_type, pet.plan_activated_at = plan.id, plan.name, days_ago(10)
    db.flush()

    response = _activate_as_admin(client, admin, pet, plan)

    assert response.status_code == 409
    assert db.query(models.Payment).count() == 0


def test_admin_activation_needs_a_payment_reference(client, db, admin, pet, plan):
    response = _activate_as_admin(client, admin, pet, plan, reference="")

    assert response.status_code == 422
    db.refresh(pet)
    assert pet.plan_id is None


def test_admin_activation_refuses_a_pet_of_another_member(client, admin, make_member, make_pet, plan):
    stranger_pet = make_pet(make_member())

    response = client.post(
        f"/admin/members/not-the-owner/pets/{stranger_pet.id}/activate-plan",
        json={"plan_id": plan.id, "payment_reference": REFERENCE},
        headers=_headers(admin),
    )

    assert response.status_code == 404


def test_admin_quotes_show_the_price_to_collect(client, admin, pet, plan):
    response = client.get(
        f"/admin/members/{pet.member_id}/pets/{pet.id}/plan-quotes",
        headers=_headers(admin),
    )

    assert response.status_code == 200
    quote = next(q for q in response.json() if q["plan_id"] == plan.id)
    assert quote["final_php"] == PLAN_PRICE
    assert quote["eligible"] is True


def test_a_manual_payment_is_labelled_direct_on_its_receipt():
    """A resent receipt must not claim an online method, nor ask PayMongo."""
    from app.invoice_utils.render import _method_label

    payment = models.Payment(provider=models.MANUAL_PAYMENT_PROVIDER, provider_source_id="unused")

    assert _method_label(payment) == "Direct payment"


def test_member_cannot_set_their_own_plan_label(client, db, member):
    """The member-level plan label shows at the clinic scan; only a grant sets it."""
    response = client.put(
        "/members/me", json={"plan_type": "Premium"}, headers=_headers(member.user)
    )

    assert response.status_code == 200
    db.refresh(member)
    assert member.plan_type is None


def test_no_receipt_is_sent_when_the_grant_did_not_happen(db, make_member, make_plan, monkeypatch):
    """A payment whose plan is gone is left pending, and gets no receipt."""
    from app import invoice_utils
    from app.routers.payments import _grant_plan

    sent = []
    monkeypatch.setattr(invoice_utils, "notify_payment_receipt", lambda _db, payment: sent.append(payment))
    payment = models.Payment(
        member_id=make_member().id, plan_id="no-such-plan", amount_php=PLAN_PRICE
    )
    db.add(payment)
    db.flush()

    _grant_plan(db, payment)

    assert payment.status == models.PaymentStatus.pending
    assert sent == []
