"""DELETE /members/me over HTTP — the guard, the password check, and the promise.

`test_account_deletion.py` covers what close_member_account() does to the rows.
This covers the endpoint around it: who is allowed to call it, what a wrong
password does, and the guarantee that actually matters to a member — that after
deleting, the credentials and the token they were holding are both dead.

The anonymous case is already swept app-wide by test_auth_guards.py's
PUBLIC_SURFACE walk, so it is not repeated here.
"""
import pytest

from app import auth as auth_utils
from app import models

PASSWORD = "correct-horse-battery-staple"


def _auth(user: models.User) -> dict:
    token = auth_utils.create_access_token({"sub": user.id, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def member(db, make_member):
    """A member whose password is a real hash, so verify_password can run."""
    member = make_member(first_name="Mario", last_name="Garbo", phone="09171234567")
    member.user.password_hash = auth_utils.hash_password(PASSWORD)
    member.user.role = models.UserRole.member
    db.flush()
    return member


def test_correct_password_closes_the_account(client, member):
    response = client.request(
        "DELETE", "/members/me", json={"password": PASSWORD}, headers=_auth(member.user)
    )

    assert response.status_code == 204


def test_wrong_password_is_refused(client, member):
    response = client.request(
        "DELETE", "/members/me", json={"password": "not-my-password"}, headers=_auth(member.user)
    )

    assert response.status_code == 403


def test_wrong_password_leaves_the_account_intact(client, db, member):
    """A failed attempt must not half-delete anything."""
    client.request(
        "DELETE", "/members/me", json={"password": "not-my-password"}, headers=_auth(member.user)
    )
    db.refresh(member)

    assert member.first_name == "Mario"


def test_an_admin_cannot_use_the_member_route(client, db):
    """require_member, not get_current_user: an admin login has no Member row,
    and must not be closable through here."""
    admin = models.User(
        email="admin@example.test",
        password_hash=auth_utils.hash_password(PASSWORD),
        role=models.UserRole.admin,
    )
    db.add(admin)
    db.flush()

    response = client.request(
        "DELETE", "/members/me", json={"password": PASSWORD}, headers=_auth(admin)
    )

    assert response.status_code == 403


def test_the_password_is_required(client, member):
    response = client.request("DELETE", "/members/me", json={}, headers=_auth(member.user))

    assert response.status_code == 422


def test_the_old_token_stops_working(client, member):
    """The guarantee the member is actually being given. The token they hold is
    valid for 7 days and lives in the device keychain, so deletion has to kill
    it — is_active is checked on every request, which is what does that."""
    headers = _auth(member.user)
    client.request("DELETE", "/members/me", json={"password": PASSWORD}, headers=headers)

    response = client.get("/members/me", headers=headers)

    assert response.status_code == 401


def test_the_old_password_no_longer_logs_in(client, member):
    email = member.user.email
    client.request(
        "DELETE", "/members/me", json={"password": PASSWORD}, headers=_auth(member.user)
    )

    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})

    assert response.status_code != 200


def test_the_email_can_be_registered_again(client, member):
    """The address is rewritten rather than held, so the person is not locked
    out of ever coming back."""
    email = member.user.email
    client.request(
        "DELETE", "/members/me", json={"password": PASSWORD}, headers=_auth(member.user)
    )

    response = client.get("/auth/check-email", params={"email": email})

    assert response.json()["available"] is True
