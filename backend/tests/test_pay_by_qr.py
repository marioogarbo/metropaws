"""Pay by QR — the company QR codes members scan while online payment is off.

Admins manage the codes; members only ever see the active ones, and only while
online payment is switched off. The refusal a member gets from the old payment
routes names the QR codes only when there is at least one to scan.
"""
import pytest

from app import auth as auth_utils
from app import models, storage
from app.routers.settings import (
    CONTACT_FOR_PAYMENT_MESSAGE,
    MANUAL_PAYMENT_MESSAGE,
    PAYMENTS_ENABLED_KEY,
)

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
def payments_off(set_app_setting):
    set_app_setting(PAYMENTS_ENABLED_KEY, "false")


@pytest.fixture
def upload_qr(client, admin):
    def _upload_qr(label: str = "GCash", account_name: str = "MetroPaws Inc.", filename: str = "qr.png"):
        return client.post(
            "/admin/payment-qr-methods",
            data={"label": label, "account_name": account_name},
            files={"image": (filename, PNG_BYTES, "application/octet-stream")},
            headers=_headers(admin),
        )

    return _upload_qr


def _stored_path(local_uploads, image_url: str):
    return local_uploads / image_url.removeprefix(f"{LOCAL_BASE_URL}/uploads/")


def _pay_by_qr(client, member):
    return client.get("/settings/pay-by-qr", headers=_headers(member.user)).json()


# --- Admin management ---


def test_an_uploaded_qr_is_stored_and_active(upload_qr, local_uploads):
    created = upload_qr().json()

    assert created["is_active"] is True
    assert _stored_path(local_uploads, created["image_url"]).exists()


def test_a_non_image_upload_is_refused(upload_qr):
    response = upload_qr(filename="qr.pdf")

    assert response.status_code == 422


def test_a_blank_label_is_refused(upload_qr):
    response = upload_qr(label="   ")

    assert response.status_code == 422


def test_new_qrs_go_to_the_end_of_the_list(upload_qr):
    upload_qr("GCash")
    second = upload_qr("GoTyme").json()

    assert second["sort_order"] == 1


def test_replacing_the_image_removes_the_old_file(client, admin, upload_qr, local_uploads):
    created = upload_qr().json()

    replaced = client.put(
        f"/admin/payment-qr-methods/{created['id']}",
        files={"image": ("new.png", PNG_BYTES, "image/png")},
        headers=_headers(admin),
    ).json()

    assert not _stored_path(local_uploads, created["image_url"]).exists()
    assert _stored_path(local_uploads, replaced["image_url"]).exists()


def test_an_admin_can_switch_a_qr_off(client, admin, upload_qr):
    created = upload_qr().json()

    updated = client.put(
        f"/admin/payment-qr-methods/{created['id']}",
        data={"is_active": "false"},
        headers=_headers(admin),
    ).json()

    assert updated["is_active"] is False


def test_reordering_sets_the_order_the_list_returns(client, admin, upload_qr):
    first = upload_qr("GCash").json()
    second = upload_qr("GoTyme").json()

    client.put(
        "/admin/payment-qr-methods/order",
        json={"ids": [second["id"], first["id"]]},
        headers=_headers(admin),
    )

    listed = client.get("/admin/payment-qr-methods", headers=_headers(admin)).json()
    assert [m["label"] for m in listed] == ["GoTyme", "GCash"]


def test_reordering_must_name_every_qr(client, admin, upload_qr):
    first = upload_qr("GCash").json()
    upload_qr("GoTyme")

    response = client.put(
        "/admin/payment-qr-methods/order",
        json={"ids": [first["id"]]},
        headers=_headers(admin),
    )

    assert response.status_code == 422


def test_deleting_a_qr_removes_its_file(client, admin, upload_qr, local_uploads):
    created = upload_qr().json()

    response = client.delete(f"/admin/payment-qr-methods/{created['id']}", headers=_headers(admin))

    assert response.status_code == 204
    assert not _stored_path(local_uploads, created["image_url"]).exists()


# --- What the member sees ---


def test_members_see_active_qrs_while_payments_are_off(client, member, upload_qr, payments_off):
    upload_qr("GCash")

    body = _pay_by_qr(client, member)

    assert [m["label"] for m in body["methods"]] == ["GCash"]


def test_members_never_see_a_switched_off_qr(client, admin, member, upload_qr, payments_off):
    created = upload_qr("GCash").json()
    client.put(
        f"/admin/payment-qr-methods/{created['id']}",
        data={"is_active": "false"},
        headers=_headers(admin),
    )

    assert _pay_by_qr(client, member)["methods"] == []


def test_members_see_no_qrs_while_payments_are_on(client, member, upload_qr):
    upload_qr("GCash")

    assert _pay_by_qr(client, member)["methods"] == []


def test_pay_by_qr_needs_a_signed_in_user(client):
    assert client.get("/settings/pay-by-qr").status_code == 401


# --- The refusal names QR codes only when there is one to scan ---


def test_without_a_qr_the_member_is_told_to_contact_metropaws(client, member, payments_off):
    assert _pay_by_qr(client, member)["message"] == CONTACT_FOR_PAYMENT_MESSAGE


def test_with_a_qr_the_member_is_told_to_pay_by_qr(client, member, upload_qr, payments_off):
    upload_qr()

    assert _pay_by_qr(client, member)["message"] == MANUAL_PAYMENT_MESSAGE


def test_old_apps_are_told_to_pay_by_qr_once_a_qr_exists(client, make_pet, member, make_plan, upload_qr, payments_off):
    """Installed apps without the QR section still call activate-plan and show its detail."""
    upload_qr()
    pet = make_pet(member)

    response = client.post(
        f"/pets/{pet.id}/activate-plan",
        json={"plan_id": make_plan(2999).id},
        headers=_headers(member.user),
    )

    assert response.json()["detail"] == MANUAL_PAYMENT_MESSAGE
