from datetime import datetime, timedelta, timezone

import pyotp
from cryptography.fernet import Fernet

from app.config import settings
from app.models import AuthSession, BackupCode, PendingAuthChallenge, User
from app.security import backup_code_digest, encrypt_totp_secret, matching_totp_step


def totp_sign_in(client, monkeypatch, *, return_to="/dashboard"):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    client.post("/auth/register", json={"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"})
    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        user.totp_enabled = True
        user.totp_secret_encrypted = encrypt_totp_secret(secret)
        db.commit()
    response = client.post(
        "/auth/login",
        json={
            "email": "person@example.com",
            "password": "Correct horse battery1!",
            "return_to": return_to,
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "requires_totp"
    return secret


def unused_totp_code(secret):
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    current_step = int(datetime.now(timezone.utc).timestamp() // 30)
    accepted = {totp.generate_otp(current_step + offset) for offset in (-1, 0, 1)}
    return next(f"{number:06d}" for number in range(1_000_000) if f"{number:06d}" not in accepted)


def test_totp_challenge_does_not_grant_private_access_until_verified(client, monkeypatch):
    secret = totp_sign_in(client, monkeypatch)
    assert client.get("/auth/me").status_code == 401

    code = pyotp.TOTP(secret, digits=6, interval=30).now()
    response = client.post("/auth/totp/verify", json={"code": code})

    assert response.status_code == 200
    assert response.json() == {"status": "authenticated", "return_to": "/dashboard"}
    assert response.cookies.get(settings.session_cookie_name)
    assert client.get("/auth/me").status_code == 200
    with client.app.state.testing_session() as db:
        challenge = db.query(PendingAuthChallenge).one()
        auth_session = db.query(AuthSession).one()
        user = db.query(User).filter_by(email="person@example.com").one()
        assert challenge.consumed_at is not None
        assert auth_session.user_id == user.id
        assert user.last_totp_step is not None


def test_expired_totp_challenge_is_rejected(client, monkeypatch):
    totp_sign_in(client, monkeypatch)
    with client.app.state.testing_session() as db:
        challenge = db.query(PendingAuthChallenge).one()
        challenge.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    response = client.post("/auth/totp/verify", json={"code": "000000"})
    assert response.status_code == 401
    assert client.get("/auth/me").status_code == 401
    with client.app.state.testing_session() as db:
        challenge = db.query(PendingAuthChallenge).one()
        assert challenge.consumed_at is not None
        assert db.query(AuthSession).count() == 0


def test_repeated_wrong_totp_codes_cancel_pending_challenge(client, monkeypatch):
    secret = totp_sign_in(client, monkeypatch)
    wrong_code = unused_totp_code(secret)

    for attempt in range(5):
        response = client.post("/auth/totp/verify", json={"code": wrong_code})
        assert response.status_code == 401
        if attempt < 4:
            assert client.get("/auth/me").status_code == 401

    with client.app.state.testing_session() as db:
        challenge = db.query(PendingAuthChallenge).one()
        assert challenge.failed_attempts == 5
        assert challenge.consumed_at is not None
        assert db.query(AuthSession).count() == 0


def test_replayed_totp_step_is_rejected(client, monkeypatch):
    secret = totp_sign_in(client, monkeypatch)
    code = pyotp.TOTP(secret, digits=6, interval=30).now()
    first = client.post("/auth/totp/verify", json={"code": code})
    assert first.status_code == 200

    client.post(
        "/auth/login",
        json={"email": "person@example.com", "password": "Correct horse battery1!"},
    )
    second = client.post("/auth/totp/verify", json={"code": code})
    assert second.status_code == 401


def test_totp_accepts_only_one_step_of_clock_drift():
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    now = 10_000 * 30

    previous_step_code = totp.generate_otp(9_999)
    too_old_code = totp.generate_otp(9_998)
    assert matching_totp_step(secret, previous_step_code, now=now) == 9_999
    assert matching_totp_step(secret, f"{previous_step_code[:3]} {previous_step_code[3:]}", now=now) == 9_999
    assert matching_totp_step(secret, too_old_code, now=now) is None


def test_selected_backup_code_is_consumed_once(client, monkeypatch):
    totp_sign_in(client, monkeypatch)
    backup_value = "ABCD-EFGH"
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        db.add(BackupCode(user_id=user.id, code_hash=backup_code_digest(backup_value)))
        db.commit()

    first = client.post("/auth/totp/verify", json={"code": backup_value, "method": "backup"})
    assert first.status_code == 200
    client.post("/auth/login", json={"email": "person@example.com", "password": "Correct horse battery1!"})
    reused = client.post("/auth/totp/verify", json={"code": backup_value, "method": "backup"})
    assert reused.status_code == 401
    with client.app.state.testing_session() as db:
        backup = db.query(BackupCode).one()
        assert backup.code_hash == backup_code_digest(backup_value)
        assert backup.used_at is not None