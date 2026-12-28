from datetime import datetime, timezone

import pyotp
from cryptography.fernet import Fernet

from app.config import settings
from app.models import AuthSession, BackupCode, SecurityAuditLog, User
from app.security import decrypt_totp_secret


def signed_in_client(client, *, monkeypatch):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    registered = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"},
    )
    assert registered.status_code == 201
    logged_in = client.post(
        "/auth/login",
        json={"email": "person@example.com", "password": "Correct horse battery1!"},
    )
    assert logged_in.status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_totp_setup_requires_authenticated_session_and_csrf(client):
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert client.post("/auth/totp/setup").status_code == 401


def test_totp_enrollment_confirms_code_before_activation_and_returns_qr(client, monkeypatch):
    csrf_token = signed_in_client(client, monkeypatch=monkeypatch)
    session_token = client.cookies.get(settings.session_cookie_name)
    with client.app.state.testing_session() as db:
        auth_session = db.query(AuthSession).one()
        assert auth_session.token_hash != session_token
        assert auth_session.csrf_token_hash != csrf_token
    assert client.get("/auth/me").status_code == 200

    missing_csrf = client.post("/auth/totp/setup")
    invalid_csrf = client.post("/auth/totp/setup", headers={"X-CSRF-Token": "wrong"})
    foreign_origin = client.post(
        "/auth/totp/setup",
        headers={"X-CSRF-Token": csrf_token, "Origin": "https://untrusted.example"},
    )
    assert missing_csrf.status_code == invalid_csrf.status_code == foreign_origin.status_code == 403

    response = client.post("/auth/totp/setup", headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200
    body = response.json()
    assert body["qr_code_data_url"].startswith("data:image/png;base64,")
    assert len(body["secret"]) >= 16
    assert response.headers["cache-control"] == "no-store"

    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        assert user.totp_enabled is False
        assert user.pending_totp_secret_encrypted != body["secret"]
        assert decrypt_totp_secret(user.pending_totp_secret_encrypted) == body["secret"]

    code = pyotp.TOTP(body["secret"], digits=6, interval=30).now()
    confirmed = client.post("/auth/totp/confirm", json={"code": code}, headers={"X-CSRF-Token": csrf_token})
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "enabled"
    assert len(confirmed.json()["backup_codes"]) == 10
    assert len(set(confirmed.json()["backup_codes"])) == 10

    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        assert user.totp_enabled is True
        assert user.pending_totp_secret_encrypted is None
        assert decrypt_totp_secret(user.totp_secret_encrypted) == body["secret"]
        backup_codes = db.query(BackupCode).filter_by(user_id=user.id).all()
        assert len(backup_codes) == 10
        assert not {backup.code_hash for backup in backup_codes} & set(confirmed.json()["backup_codes"])
        events = db.query(SecurityAuditLog).all()
        details = str([(event.event_type, event.outcome, event.reason, event.ip_address) for event in events])
        provisioning_uri = pyotp.TOTP(body["secret"], digits=6, interval=30).provisioning_uri(
            name=user.email, issuer_name="ICT301"
        )
        for secret_value in [body["secret"], body["qr_code_data_url"], provisioning_uri, code,
                             session_token, csrf_token, *confirmed.json()["backup_codes"]]:
            assert secret_value not in details


def test_invalid_enrollment_code_leaves_two_step_verification_pending(client, monkeypatch):
    csrf_token = signed_in_client(client, monkeypatch=monkeypatch)
    started = client.post("/auth/totp/setup", headers={"X-CSRF-Token": csrf_token})
    secret = started.json()["secret"]
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    current_step = int(datetime.now(timezone.utc).timestamp() // 30)
    valid_codes = {totp.generate_otp(current_step + offset) for offset in (-1, 0, 1)}
    invalid_code = next(code for code in (f"{number:06d}" for number in range(1_000_000)) if code not in valid_codes)

    response = client.post(
        "/auth/totp/confirm",
        json={"code": invalid_code},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 400
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        assert user.totp_enabled is False
        assert user.pending_totp_secret_encrypted is not None