from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.models import AuthSession, LoginAttempt, LoginThrottle, PendingAuthChallenge, SecurityAuditLog, User
from app.security import hash_password, token_digest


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

    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password is incorrect"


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


def test_five_failures_lock_account_and_audit_until_expiry(client):
    user_id = add_user(client)
    for _ in range(5):
        assert client.post("/auth/login", json={"email": "person@example.com", "password": "wrong-pass"}).status_code == 401
    response = client.post("/auth/login", json={"email": "person@example.com", "password": "correct horse battery"})
    assert response.status_code == 429
    with client.app.state.testing_session() as db:
        throttle = db.query(LoginThrottle).one()
        assert db.query(LoginAttempt).count() == 5
        assert throttle.locked_until.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc) + timedelta(minutes=14)
        assert db.query(SecurityAuditLog).filter_by(user_id=user_id, event_type="sign_in_lockout").count() == 1
        throttle.locked_until = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    assert client.post("/auth/login", json={"email": "person@example.com", "password": "correct horse battery"}).status_code == 200
    with client.app.state.testing_session() as db:
        assert db.query(LoginAttempt).count() == 0


def test_unknown_account_has_same_lockout(client):
    for _ in range(5):
        assert client.post("/auth/login", json={"email": "missing@example.com", "password": "wrong-pass"}).status_code == 401
    assert client.post("/auth/login", json={"email": "missing@example.com", "password": "wrong-pass"}).status_code == 429


def test_failures_use_rolling_fifteen_minute_window(client):
    add_user(client)
    now = datetime.now(timezone.utc)
    with client.app.state.testing_session() as db:
        db.add(LoginAttempt(account_key=token_digest("person@example.com"), is_second_factor=False, created_at=now - timedelta(minutes=16)))
        for _ in range(4):
            db.add(LoginAttempt(account_key=token_digest("person@example.com"), is_second_factor=False, created_at=now - timedelta(minutes=2)))
        db.commit()
    assert client.post("/auth/login", json={"email": "person@example.com", "password": "wrong-pass"}).status_code == 401
    assert client.post("/auth/login", json={"email": "person@example.com", "password": "correct horse battery"}).status_code == 429


def test_concurrent_failures_are_counted_without_lost_updates(client):
    add_user(client)

    def try_login(_):
        with TestClient(client.app) as concurrent_client:
            return concurrent_client.post("/auth/login", json={"email": "person@example.com", "password": "wrong-pass"}).status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = list(pool.map(try_login, range(6)))
    assert sorted(statuses) == [401, 401, 401, 401, 401, 429]


def test_active_status_and_role_are_rechecked_for_existing_session(client):
    user_id = add_user(client)
    assert client.post("/auth/login", json={"email": "person@example.com", "password": "correct horse battery"}).status_code == 200
    with client.app.state.testing_session() as db:
        user = db.get(User, user_id)
        user.role = "admin"
        db.commit()
    assert client.get("/auth/me").json()["role"] == "admin"
    with client.app.state.testing_session() as db:
        user = db.get(User, user_id)
        user.role = "user"
        db.commit()
    assert client.get("/auth/me").json()["role"] == "user"
    with client.app.state.testing_session() as db:
        db.get(User, user_id).is_active = False
        db.commit()
    assert client.get("/auth/me").status_code == 401