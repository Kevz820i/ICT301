from datetime import datetime, timedelta, timezone

from app.models import AuthSession, PendingAuthChallenge, User
from app.security import hash_password


def add_user(client, *, email="person@example.com", active=True, totp_enabled=False):
    with client.app.state.testing_session() as db:
        user = User(
            email=email,
            password_hash=hash_password("correct horse battery"),
            is_active=active,
            totp_enabled=totp_enabled,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


def test_login_uses_same_message_for_unknown_email_and_bad_password(client):
    add_user(client)
    unknown = client.post("/auth/login", json={"email": "missing@example.com", "password": "wrong-pass"})
    wrong_password = client.post("/auth/login", json={"email": "person@example.com", "password": "wrong-pass"})

    assert unknown.status_code == wrong_password.status_code == 401
    assert unknown.json() == wrong_password.json() == {"detail": "Email or password is incorrect"}


def test_deactivated_user_cannot_sign_in(client):
    add_user(client, active=False)
    response = client.post("/auth/login", json={"email": "person@example.com", "password": "correct horse battery"})

    assert response.status_code == 403
    assert "contact an administrator" in response.json()["detail"].lower()


def test_totp_account_gets_only_a_five_minute_pending_challenge(client):
    user_id = add_user(client, totp_enabled=True)
    response = client.post(
        "/auth/login",
        json={"email": "person@example.com", "password": "correct horse battery", "return_to": "/account/security"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "requires_totp", "return_to": "/account/security"}
    assert response.cookies.get("ict301_challenge")
    assert "httponly" in response.headers["set-cookie"].lower()
    with client.app.state.testing_session() as db:
        challenge = db.query(PendingAuthChallenge).filter_by(user_id=user_id).one()
        now = datetime.now(timezone.utc)
        expires_at = challenge.expires_at.replace(tzinfo=timezone.utc)
        assert expires_at <= now + timedelta(minutes=5)
        assert expires_at >= now + timedelta(minutes=4, seconds=55)
        assert challenge.token_hash != response.cookies["ict301_challenge"]
        assert db.query(AuthSession).filter_by(user_id=user_id).count() == 0


def test_login_rejects_external_return_destination(client):
    add_user(client)
    response = client.post(
        "/auth/login",
        json={"email": "person@example.com", "password": "correct horse battery", "return_to": "https://evil.example/"},
    )
    assert response.status_code == 200
    assert response.json()["return_to"] == "/"