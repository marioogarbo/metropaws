"""Proof of payment for Pay by QR — so a member cannot pay twice for one plan.

A member who paid by QR says so in the app. While that proof waits, the app
shows "waiting for confirmation" instead of the QR codes and a second proof is
refused. An admin confirms (the plan is granted at the price the member was
quoted) or rejects (the member sees why, and the codes again).
"""
import pytest

from app import auth as auth_utils
from app import models, storage
from app.routers.payments import PROOF_ALREADY_SENT_MESSAGE
from app.routers.settings import PAYMENTS_ENABLED_KEY

PLAN_PRICE = 2999
RAISED_PRICE = 3499
HIGHER_PLAN_PRICE = 4999
REFERENCE = "GCASH-7788"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
LOCAL_BASE_URL = "http://localhost:8000"


def _headers(user: models.User) -> dict:
    token = auth_utils.create_access_token({"sub": user.id, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def local_uploads(tmp_path, monkeypatch):
    """Every upload lands in a scratch folder, never in uploads/ or Supabase."""
    monkeypatch.setattr(storage, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(storage, "BASE_URL", LOCAL_BASE_URL)
    monkeypatch.setattr(storage, "storage_is_durable", lambda: False)
    return tmp_path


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


@pytest.fixture
def submit(client, member, pet, plan):
    def _submit(reference: str | None = REFERENCE, screenshot: tuple | None = None, **form):
        data = {"pet_id": pet.id, "plan_id": plan.id, **form}
        if reference is not None:
            data["reference_number"] = reference
        files = {"screenshot": screenshot} if screenshot else None
        return client.post(
            "/payments/qr-proofs", data=data, files=files, headers=_headers(member.user)
        )

    return _submit


def _proof_shown_to_member(client, member, pet):
    response = client.get(
        "/settings/pay-by-qr", params={"pet_id": pet.id}, headers=_headers(member.user)
    )
    return response.json()["proof"]


def _confirm(client, admin, proof_id, reference=None):
    return client.post(
        f"/admin/payment-proofs/{proof_id}/confirm",
        json={"payment_reference": reference},
        headers=_headers(admin),
    )


def _reject(client, admin, proof_id, reason="The amount did not arrive."):
    return client.post(
        f"/admin/payment-proofs/{proof_id}/reject",
        json={"reason": reason},
        headers=_headers(admin),
    )


# --- The member sends proof ---


def test_a_proof_records_the_quoted_amount_in_centavos(submit, payments_off):
    proof = submit().json()

    assert proof["quoted_amount_centavos"] == PLAN_PRICE * 100


def test_a_proof_starts_pending(submit, payments_off):
    assert submit().json()["status"] == "pending"


def test_a_proof_keeps_the_pack_discount_it_was_quoted(
    client, db, member, make_plan, make_pet, days_ago, payments_off
):
    anchor_plan = make_plan(HIGHER_PLAN_PRICE)
    make_pet(member, plan_id=anchor_plan.id, plan_type=anchor_plan.name, plan_activated_at=days_ago(10))
    cheaper_plan = make_plan(PLAN_PRICE)
    second_pet = make_pet(member)

    proof = client.post(
        "/payments/qr-proofs",
        data={"pet_id": second_pet.id, "plan_id": cheaper_plan.id},
        headers=_headers(member.user),
    ).json()

    assert proof["quoted_discount_centavos"] > 0
    assert proof["quoted_amount_centavos"] + proof["quoted_discount_centavos"] == PLAN_PRICE * 100


def test_a_proof_can_carry_a_screenshot(submit, local_uploads, payments_off):
    proof = submit(screenshot=("paid.png", PNG_BYTES, "image/png")).json()

    stored = local_uploads / proof["screenshot_url"].removeprefix(f"{LOCAL_BASE_URL}/uploads/")
    assert stored.exists()


def test_a_non_image_screenshot_is_refused(submit, payments_off):
    response = submit(screenshot=("paid.pdf", b"%PDF-1.4", "application/pdf"))

    assert response.status_code == 422


def test_the_reference_number_is_optional(submit, payments_off):
    proof = submit(reference=None).json()

    assert proof["reference_number"] is None


def test_a_blank_reference_is_stored_as_none(submit, payments_off):
    assert submit(reference="   ").json()["reference_number"] is None


def test_an_over_long_reference_is_refused(submit, payments_off):
    assert submit(reference="9" * 101).status_code == 422


def test_a_second_proof_is_refused_while_one_is_pending(submit, payments_off):
    submit()

    response = submit()

    assert response.status_code == 409
    assert response.json()["detail"] == PROOF_ALREADY_SENT_MESSAGE


def test_a_new_proof_is_allowed_after_a_rejection(client, admin, submit, payments_off):
    _reject(client, admin, submit().json()["id"])

    assert submit().status_code == 201


def test_no_proof_is_taken_while_online_payment_is_on(submit):
    assert submit().status_code == 400


def test_a_proof_for_another_members_pet_is_refused(client, member, make_member, make_pet, plan, payments_off):
    stranger_pet = make_pet(make_member())

    response = client.post(
        "/payments/qr-proofs",
        data={"pet_id": stranger_pet.id, "plan_id": plan.id},
        headers=_headers(member.user),
    )

    assert response.status_code == 404


def test_a_proof_for_a_plan_the_pet_cannot_buy_is_refused(db, pet, plan, submit, days_ago, payments_off):
    pet.plan_id, pet.plan_type, pet.plan_activated_at = plan.id, plan.name, days_ago(10)
    db.flush()

    assert submit().status_code == 409


def test_an_admin_cannot_send_proof(client, admin, pet, plan, payments_off):
    response = client.post(
        "/payments/qr-proofs",
        data={"pet_id": pet.id, "plan_id": plan.id},
        headers=_headers(admin),
    )

    assert response.status_code == 403


def test_sending_proof_needs_a_signed_in_user(client, pet, plan):
    response = client.post("/payments/qr-proofs", data={"pet_id": pet.id, "plan_id": plan.id})

    assert response.status_code == 401


def test_sending_proof_grants_nothing(db, pet, submit, payments_off):
    submit()

    db.refresh(pet)
    assert pet.plan_id is None


# --- What the app shows for the pet ---


def test_the_app_sees_the_pending_proof(client, member, pet, submit, payments_off):
    submit()

    assert _proof_shown_to_member(client, member, pet)["status"] == "pending"


def test_the_app_sees_a_rejection_and_its_reason(client, admin, member, pet, submit, payments_off):
    _reject(client, admin, submit().json()["id"], reason="Wrong amount.")

    assert _proof_shown_to_member(client, member, pet)["rejection_reason"] == "Wrong amount."


def test_the_app_sees_no_proof_once_confirmed(client, admin, member, pet, submit, payments_off):
    _confirm(client, admin, submit().json()["id"])

    assert _proof_shown_to_member(client, member, pet) is None


def test_another_member_never_sees_the_proof(client, make_member, pet, submit, payments_off):
    submit()

    assert _proof_shown_to_member(client, make_member(), pet) is None


def test_pay_by_qr_without_a_pet_shows_no_proof(client, member, submit, payments_off):
    submit()

    response = client.get("/settings/pay-by-qr", headers=_headers(member.user))

    assert response.json()["proof"] is None


# --- The admin reviews ---


def test_the_admin_queue_lists_pending_proofs(client, admin, pet, submit, payments_off):
    submit()

    queue = client.get("/admin/payment-proofs", headers=_headers(admin)).json()

    assert [proof["pet_name"] for proof in queue] == [pet.name]


def test_the_admin_queue_leaves_out_reviewed_proofs(client, admin, submit, payments_off):
    _reject(client, admin, submit().json()["id"])

    assert client.get("/admin/payment-proofs", headers=_headers(admin)).json() == []


def test_confirming_grants_the_plan(client, db, admin, pet, plan, submit, payments_off):
    _confirm(client, admin, submit().json()["id"])

    db.refresh(pet)
    assert pet.plan_id == plan.id


def test_confirming_records_the_quoted_price_not_todays(client, db, admin, plan, submit, payments_off):
    """The member paid what the app showed them; a later price change must not alter it."""
    proof_id = submit().json()["id"]
    plan.price = RAISED_PRICE
    db.flush()

    payment = _confirm(client, admin, proof_id).json()

    assert payment["amount_php"] == PLAN_PRICE


def test_confirming_uses_the_members_reference(client, db, admin, submit, payments_off):
    payment_id = _confirm(client, admin, submit().json()["id"]).json()["id"]

    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).one()
    assert payment.provider_payment_id == REFERENCE


def test_the_admins_reference_wins_over_the_members(client, db, admin, submit, payments_off):
    payment_id = _confirm(client, admin, submit().json()["id"], reference="BANK-1").json()["id"]

    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).one()
    assert payment.provider_payment_id == "BANK-1"


def test_confirming_without_any_reference_is_refused(client, db, admin, pet, submit, payments_off):
    response = _confirm(client, admin, submit(reference=None).json()["id"])

    assert response.status_code == 422
    db.refresh(pet)
    assert pet.plan_id is None


def test_confirming_links_the_proof_to_its_payment(client, db, admin, submit, payments_off):
    proof_id = submit().json()["id"]
    payment_id = _confirm(client, admin, proof_id).json()["id"]

    proof = db.query(models.PaymentProofSubmission).filter_by(id=proof_id).one()
    assert proof.payment_id == payment_id


def test_a_proof_cannot_be_confirmed_twice(client, db, admin, submit, payments_off):
    proof_id = submit().json()["id"]
    _confirm(client, admin, proof_id)

    response = _confirm(client, admin, proof_id)

    assert response.status_code == 409
    assert db.query(models.Payment).count() == 1


def test_a_rejected_proof_cannot_be_confirmed(client, admin, submit, payments_off):
    proof_id = submit().json()["id"]
    _reject(client, admin, proof_id)

    assert _confirm(client, admin, proof_id).status_code == 409


def test_rejecting_needs_a_reason(client, admin, submit, payments_off):
    assert _reject(client, admin, submit().json()["id"], reason="   ").status_code == 422


def test_confirming_rechecks_the_upgrade_rules(client, db, admin, pet, plan, submit, days_ago, payments_off):
    """The pet may have been given this plan another way since the member paid."""
    proof_id = submit().json()["id"]
    pet.plan_id, pet.plan_type, pet.plan_activated_at = plan.id, plan.name, days_ago(1)
    db.flush()

    assert _confirm(client, admin, proof_id).status_code == 409


def test_activating_in_person_also_closes_the_pending_proof(
    client, admin, member, pet, plan, submit, payments_off
):
    """Otherwise the app would wait for a confirmation that never comes."""
    submit()

    client.post(
        f"/admin/members/{pet.member_id}/pets/{pet.id}/activate-plan",
        json={"plan_id": plan.id, "payment_reference": REFERENCE},
        headers=_headers(admin),
    )

    assert _proof_shown_to_member(client, member, pet) is None


# --- Edges around the proof ---


def _switch_payments_on(db):
    db.query(models.AppSetting).filter_by(key=PAYMENTS_ENABLED_KEY).one().value = "true"
    db.flush()


def test_online_checkout_is_refused_while_a_proof_is_pending(client, db, member, pet, plan, submit, payments_off):
    """Online payment may return before an admin has checked the QR payment."""
    submit()
    _switch_payments_on(db)

    response = client.post(
        "/payments/checkout",
        json={"plan_id": plan.id, "pet_id": pet.id},
        headers=_headers(member.user),
    )

    assert response.status_code == 409
    assert response.json()["detail"] == PROOF_ALREADY_SENT_MESSAGE


def test_a_member_can_still_delete_a_pet_with_a_proof(client, db, member, pet, submit, payments_off):
    proof_id = submit().json()["id"]

    response = client.delete(f"/pets/{pet.id}", headers=_headers(member.user))

    assert response.status_code == 204
    assert db.query(models.PaymentProofSubmission).filter_by(id=proof_id).one().pet_id is None


def test_a_proof_for_a_removed_pet_cannot_be_confirmed(client, admin, member, pet, submit, payments_off):
    proof_id = submit().json()["id"]
    client.delete(f"/pets/{pet.id}", headers=_headers(member.user))

    assert _confirm(client, admin, proof_id).status_code == 409


def test_a_rejection_is_forgotten_once_the_pet_gets_its_plan(client, admin, member, pet, plan, submit, payments_off):
    """Otherwise the old reason would greet the member again at renewal."""
    _reject(client, admin, submit().json()["id"])

    client.post(
        f"/admin/members/{pet.member_id}/pets/{pet.id}/activate-plan",
        json={"plan_id": plan.id, "payment_reference": REFERENCE},
        headers=_headers(admin),
    )

    assert _proof_shown_to_member(client, member, pet) is None


# --- Admin deletes (Postgres enforces the FK; SQLite doesn't, so check rows) ---


def test_an_admin_pet_delete_keeps_the_proof_unlinked(client, db, admin, pet, submit, payments_off):
    proof_id = submit().json()["id"]

    response = client.delete(f"/admin/members/{pet.member_id}/pets/{pet.id}", headers=_headers(admin))

    assert response.status_code == 204
    assert db.query(models.PaymentProofSubmission).filter_by(id=proof_id).one().pet_id is None


def test_an_admin_cannot_delete_a_member_who_sent_proof(client, db, admin, member, submit, payments_off):
    proof_id = submit().json()["id"]

    response = client.delete(f"/admin/members/{member.id}", headers=_headers(admin))

    assert response.status_code == 409
    assert db.query(models.PaymentProofSubmission).filter_by(id=proof_id).one().member_id == member.id


# --- The member is told about a rejection ---


def test_a_rejection_notifies_the_member_with_the_reason(client, db, admin, member, submit, payments_off):
    proof_id = submit().json()["id"]

    _reject(client, admin, proof_id, reason="Wrong amount.")

    notification = db.query(models.Notification).filter_by(member_id=member.id).one()
    assert notification.reference_id == proof_id
    assert "Wrong amount." in notification.body


def test_a_confirmation_sends_no_rejection_notice(client, db, admin, member, submit, payments_off):
    _confirm(client, admin, submit().json()["id"])

    assert db.query(models.Notification).filter_by(member_id=member.id, type="payment_proof").count() == 0


# --- Account closure ---


@pytest.fixture
def closed_with_proof(client, db, member, submit, payments_off, local_uploads):
    from app.domain.account_deletion import close_member_account

    proof = submit(screenshot=("paid.png", PNG_BYTES, "image/png")).json()
    stored = local_uploads / proof["screenshot_url"].removeprefix(f"{LOCAL_BASE_URL}/uploads/")
    close_member_account(db, member, member.user)
    db.flush()
    return db.query(models.PaymentProofSubmission).filter_by(id=proof["id"]).one(), stored


def test_closing_the_account_deletes_the_proof_screenshot(closed_with_proof):
    proof, stored = closed_with_proof

    assert proof.screenshot_url is None
    assert not stored.exists()


def test_closing_the_account_clears_the_reference(closed_with_proof):
    proof, _ = closed_with_proof

    assert proof.reference_number is None


def test_closing_the_account_takes_a_pending_proof_out_of_the_queue(closed_with_proof):
    proof, _ = closed_with_proof

    assert proof.status == models.PaymentProofStatus.rejected


def test_closing_the_account_keeps_the_amount_on_record(closed_with_proof):
    proof, _ = closed_with_proof

    assert proof.quoted_amount_centavos == PLAN_PRICE * 100
