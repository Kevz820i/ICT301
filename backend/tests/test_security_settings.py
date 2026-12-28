from datetime import datetime, timezone

import pyotp
from cryptography.fernet import Fernet

from app.config import settings
from app.models import BackupCode, SecurityAuditLog, User
from app.security import backup_code_digest, encrypt_totp_secret, hash_password


def enrolled_user(client, monkeypatch, *, role="user"):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    if role == "user":
        client.post(
            "/auth/register",
            json={"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"},
        )
    else:
        with client.app.state.testing_session() as db:
            db.add(
                User(
                    email="person@example.com",
                    password_hash=hash_password("Correct horse battery1!"),
                    role=role,
                )
            )
            db.commit()
    login = client.post("/auth/login", json={"email": "person@example.com", "password": "Correct horse battery1!"})
    assert login.status_code == 200
    csrf_token = client.cookies.get(settings.csrf_cookie_name)

    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        user.pending_totp_secret_encrypted = encrypt_totp_secret(secret)
        db.commit()
    current_step = int(datetime.now(timezone.utc).timestamp() // 30)
    code = pyotp.TOTP(secret, digits=6, interval=30).generate_otp(current_step)
    confirmed = client.post("/auth/totp/confirm", json={"code": code}, headers={"X-CSRF-Token": csrf_token})
    assert confirmed.status_code == 200
    return secret, csrf_token, confirmed.json()["backup_codes"]


def test_backup_code_regeneration_replaces_old_codes_once(client, monkeypatch):
    old_codes = enrolled_user(client, monkeypatch)[2]
    response = client.post("/auth/totp/backup-codes/regenerate", headers={"X-CSRF-Token": client.cookies.get(settings.csrf_cookie_name)})

    assert response.status_code == 200
    new_codes = response.json()["backup_codes"]
    assert len(new_codes) == 10
    assert not set(old_codes) & set(new_codes)
    with client.app.state.testing_session() as db:
        stored_hashes = {item.code_hash for item in db.query(BackupCode).all()}
        assert stored_hashes == {backup_code_digest(code) for code in new_codes}
        events = db.query(SecurityAuditLog).all()
        assert {"totp_enabled", "backup_codes_regenerated"} <= {event.event_type for event in events}
        assert all(code not in str([(event.event_type, event.reason) for event in events]) for code in old_codes + new_codes)


def test_user_can_disable_totp_only_with_password_and_fresh_code(client, monkeypatch):
    secret, csrf_token, _ = enrolled_user(client, monkeypatch)
    current_step = int(datetime.now(timezone.utc).timestamp() // 30)
    fresh_code = pyotp.TOTP(secret, digits=6, interval=30).generate_otp(current_step + 1)

    response = client.post(
        "/auth/totp/disable",
        json={"password": "Correct horse battery1!", "code": fresh_code},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "disabled"}
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        assert user.totp_enabled is False
        assert user.totp_secret_encrypted is None
        assert db.query(BackupCode).filter_by(user_id=user.id).count() == 0
        assert db.query(SecurityAuditLog).filter_by(user_id=user.id, event_type="totp_disabled", outcome="success").count() == 1


def test_user_cannot_disable_totp_with_wrong_password(client, monkeypatch):
    secret, csrf_token, _ = enrolled_user(client, monkeypatch)
    current_step = int(datetime.now(timezone.utc).timestamp() // 30)
    code = pyotp.TOTP(secret, digits=6, interval=30).generate_otp(current_step + 1)
    response = client.post(
        "/auth/totp/disable",
        json={"password": "wrong-password", "code": code},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 401
    with client.app.state.testing_session() as db:
        assert db.query(SecurityAuditLog).filter_by(event_type="totp_disable_failed", outcome="failure").count() == 1


def test_admin_must_enroll_and_cannot_disable_totp(client, monkeypatch):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    with client.app.state.testing_session() as db:
        db.add(User(email="admin@example.com", password_hash=hash_password("Correct horse battery1!"), role="admin"))
        db.commit()

    response = client.post("/auth/login", json={"email": "admin@example.com", "password": "Correct horse battery1!"})
    assert response.status_code == 200
    assert response.json()["status"] == "requires_totp_setup"
    csrf_token = client.cookies.get(settings.csrf_cookie_name)
    denied = client.post(
        "/auth/totp/disable",
        json={"password": "Correct horse battery1!", "code": "123456"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert denied.status_code == 403