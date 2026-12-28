import os
import subprocess
import sys

import pytest
from cryptography.fernet import Fernet
from pydantic import ValidationError

from app.config import Settings, settings
from app.security import decrypt_totp_secret, encrypt_totp_secret


def test_production_startup_rejects_missing_key():
    env = {**os.environ, "ENVIRONMENT": "production", "TOTP_ENCRYPTION_KEY": "", "COOKIE_SECURE": "true"}
    result = subprocess.run([sys.executable, "-c", "from app.main import app"], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "TOTP_ENCRYPTION_KEY is required in production" in result.stderr


def test_production_requires_secure_cookie_and_valid_key():
    key = Fernet.generate_key().decode("ascii")
    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(_env_file=None, environment="production", totp_encryption_key=key, cookie_secure=False)
    with pytest.raises(ValidationError, match="valid Fernet key"):
        Settings(_env_file=None, environment="production", totp_encryption_key="invalid", cookie_secure=True)
    assert Settings(_env_file=None, environment="production", totp_encryption_key=key, cookie_secure=True).cookie_secure


def test_totp_secret_encryption_round_trip(monkeypatch):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))
    encrypted = encrypt_totp_secret("example-secret")
    assert encrypted != "example-secret"
    assert decrypt_totp_secret(encrypted) == "example-secret"
