from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pyotp
from fastapi.testclient import TestClient

from app.config import settings
from app.models import AuthSession, BackupCode, PendingAuthChallenge, SecurityAuditLog, User
from app.security import backup_code_digest, encrypt_totp_secret, hash_password, token_digest


PASSWORD = "Correct horse battery1!"


def create_accounts(client):
    admin_secret = pyotp.random_base32()
    target_secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        admin = User(email="admin@example.com", role="admin", password_hash=hash_password(PASSWORD),
                     totp_enabled=True, totp_secret_encrypted=encrypt_totp_secret(admin_secret))
        target = User(email="target@example.com", password_hash=hash_password(PASSWORD),
                      totp_enabled=True, totp_secret_encrypted=encrypt_totp_secret(target_secret))
        db.add_all([admin, target])
        db.flush()
        db.add(BackupCode(user_id=target.id, code_hash=backup_code_digest("OLD-RECOVERY")))
        db.add(AuthSession(id=str(uuid4()), user_id=target.id, token_hash=token_digest("target-session"),
                           csrf_token_hash="target-csrf"))
        db.add(PendingAuthChallenge(id=str(uuid4()), user_id=target.id, token_hash=token_digest("target-challenge"),
                                    expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)))
        db.commit()
        return admin_secret, target_secret, admin.id, target.id


def sign_in_admin(client, secret):
    assert client.post("/auth/login", json={"email": "admin@example.com", "password": PASSWORD}).json()["status"] == "requires_totp"
    assert client.post("/auth/totp/verify", json={"code": pyotp.TOTP(secret).now()}).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_admin_reset_invalidates_target_and_requires_reenrollment(client):
    admin_secret, target_secret, admin_id, target_id = create_accounts(client)
    with TestClient(client.app, client=("127.0.0.1", 50001)) as existing_session:
        existing_session.cookies.set(settings.session_cookie_name, "target-session")
        assert existing_session.get("/auth/me").status_code == 200
    csrf = sign_in_admin(client, admin_secret)
    response = client.post("/auth/totp/admin-reset", json={"email": "Target@Example.com"}, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 200
    with client.app.state.testing_session() as db:
        target = db.get(User, target_id)
        assert target.totp_reenrollment_required
        assert not target.totp_enabled and target.totp_secret_encrypted is None
        assert db.query(BackupCode).filter_by(user_id=target_id).count() == 0
        assert db.query(AuthSession).filter_by(user_id=target_id).one().revoked_at is not None
        assert db.query(PendingAuthChallenge).filter_by(user_id=target_id).one().consumed_at is not None
        assert db.query(SecurityAuditLog).filter_by(user_id=admin_id, target_user_id=target_id, event_type="totp_admin_reset").count() == 1

    with TestClient(client.app, client=("127.0.0.1", 50002)) as target_client:
        target_client.cookies.set(settings.session_cookie_name, "target-session")
        assert target_client.get("/auth/me").status_code == 401
        target_client.cookies.set("ict301_challenge", "target-challenge")
        assert target_client.post("/auth/totp/verify", json={"code": pyotp.TOTP(target_secret).now()}).status_code == 401
        assert target_client.post("/auth/totp/verify", json={"code": "OLD-RECOVERY", "method": "backup"}).status_code == 401
        login = target_client.post("/auth/login", json={"email": "target@example.com", "password": PASSWORD})
        assert login.json()["status"] == "requires_totp_setup"
        assert target_client.get("/auth/me").json()["totp_reenrollment_required"] is True
        assert target_client.get("/users/me/profile").status_code == 403
        target_csrf = target_client.cookies.get(settings.csrf_cookie_name)
        setup = target_client.post("/auth/totp/setup", headers={"X-CSRF-Token": target_csrf}).json()
        confirm = target_client.post("/auth/totp/confirm", json={"code": pyotp.TOTP(setup["secret"]).now()}, headers={"X-CSRF-Token": target_csrf})
        assert confirm.status_code == 200
        assert len(confirm.json()["backup_codes"]) == 10
        assert target_client.get("/users/me/profile").status_code == 200


def test_reset_denies_users_and_admin_self_reset(client):
    admin_secret, _, _, target_id = create_accounts(client)
    with TestClient(client.app, client=("127.0.0.1", 50003)) as other:
        with client.app.state.testing_session() as db:
            target = db.get(User, target_id)
            target.totp_enabled = False
            db.commit()
        other.post("/auth/login", json={"email": "target@example.com", "password": PASSWORD})
        csrf = other.cookies.get(settings.csrf_cookie_name)
        assert other.post("/auth/totp/admin-reset", json={"email": "admin@example.com"}, headers={"X-CSRF-Token": csrf}).status_code == 403
    csrf = sign_in_admin(client, admin_secret)
    assert client.post("/auth/totp/admin-reset", json={"email": "admin@example.com"}, headers={"X-CSRF-Token": csrf}).status_code == 403


def test_unenrolled_admin_cannot_reset_another_account(client):
    create_accounts(client)
    with client.app.state.testing_session() as db:
        admin = db.query(User).filter_by(email="admin@example.com").one()
        admin.totp_enabled = False
        db.commit()
    assert client.post("/auth/login", json={"email": "admin@example.com", "password": PASSWORD}).json()["status"] == "requires_totp_setup"
    csrf = client.cookies.get(settings.csrf_cookie_name)
    assert client.post("/auth/totp/admin-reset", json={"email": "target@example.com"}, headers={"X-CSRF-Token": csrf}).status_code == 403


def test_enrolled_admin_requires_verified_session_for_reset(client):
    create_accounts(client)
    with client.app.state.testing_session() as db:
        admin = db.query(User).filter_by(email="admin@example.com").one()
        db.add(AuthSession(id=str(uuid4()), user_id=admin.id, token_hash=token_digest("unverified-session"),
                           csrf_token_hash=token_digest("csrf"), second_factor_verified=False))
        db.commit()
    client.cookies.set(settings.session_cookie_name, "unverified-session")
    client.cookies.set(settings.csrf_cookie_name, "csrf")
    assert client.post("/auth/totp/admin-reset", json={"email": "target@example.com"}, headers={"X-CSRF-Token": "csrf"}).status_code == 401
