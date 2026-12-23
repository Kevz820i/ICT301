from datetime import datetime, timezone

import pyotp
from cryptography.fernet import Fernet

from app.config import settings
from app.models import AuthSession, User
from app.security import encrypt_totp_secret, hash_password, verify_password


def create_enrolled_user(client, monkeypatch, email="reset@example.com"):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        db.add(
            User(
                email=email,
                password_hash=hash_password("OldPassword123!"),
                totp_enabled=True,
                totp_secret_encrypted=encrypt_totp_secret(secret),
            )
        )
        db.commit()
    return secret


def test_authenticator_password_reset_updates_bcrypt_and_revokes_sessions(client, monkeypatch):
    secret = create_enrolled_user(client, monkeypatch)
    code = pyotp.TOTP(secret, digits=6, interval=30).now()

    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="reset@example.com").one()
        db.add(
            AuthSession(
                id="existing-session",
                user_id=user.id,
                token_hash="a" * 64,
                csrf_token_hash="b" * 64,
                created_at=datetime.now(timezone.utc),
                last_activity_at=datetime.now(timezone.utc),
            )
        )
        db.commit()

    response = client.post(
        "/auth/reset-password",
        json={
            "email": "reset@example.com",
            "code": code,
            "new_password": "UniqueResetPassword123!",
            "confirm_password": "UniqueResetPassword123!",
        },
    )

    assert response.status_code == 200
    assert "Password reset" in response.json()["status"]
    assert "password_hash" not in response.text.lower()
    assert "$2" not in response.text

    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="reset@example.com").one()
        assert verify_password("UniqueResetPassword123!", user.password_hash)
        assert db.query(AuthSession).filter_by(user_id=user.id).one().revoked_at is not None


def test_password_reset_rejects_wrong_totp_code(client, monkeypatch):
    secret = create_enrolled_user(client, monkeypatch)
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    wrong_code = next(str(number).zfill(6) for number in range(1000000) if str(number).zfill(6) not in {totp.now()})

    response = client.post(
        "/auth/reset-password",
        json={
            "email": "reset@example.com",
            "code": wrong_code,
            "new_password": "UniqueResetPassword123!",
            "confirm_password": "UniqueResetPassword123!",
        },
    )

    assert response.status_code == 401


def test_password_reset_rejects_unknown_or_no_totp_account(client, monkeypatch):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    unknown = client.post(
        "/auth/reset-password",
        json={"email": "missing@example.com", "code": "123456", "new_password": "UniqueResetPassword123!", "confirm_password": "UniqueResetPassword123!"},
    )
    assert unknown.status_code == 401

    with client.app.state.testing_session() as db:
        db.add(User(email="no-totp@example.com", password_hash=hash_password("OldPassword123!"), totp_enabled=False))
        db.commit()
    no_totp = client.post(
        "/auth/reset-password",
        json={"email": "no-totp@example.com", "code": "123456", "new_password": "UniqueResetPassword123!", "confirm_password": "UniqueResetPassword123!"},
    )
    assert no_totp.status_code == 401


def test_password_reset_rejects_current_password(client, monkeypatch):
    secret = create_enrolled_user(client, monkeypatch)
    code = pyotp.TOTP(secret, digits=6, interval=30).now()

    response = client.post(
        "/auth/reset-password",
        json={"email": "reset@example.com", "code": code, "new_password": "OldPassword123!", "confirm_password": "OldPassword123!"},
    )

    assert response.status_code == 400
