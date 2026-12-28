import hashlib
import hmac
import io
import secrets
from base64 import b64encode
from urllib.parse import urlsplit

import bcrypt
import pyotp
import qrcode
from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (ValueError, TypeError):
        return False


def new_opaque_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def login_throttle_digest(email: str) -> str:
    if not settings.totp_encryption_key:
        raise RuntimeError("TOTP_ENCRYPTION_KEY is required for login throttling")
    return hmac.new(
        settings.totp_encryption_key.encode("ascii"),
        b"login-throttle:" + email.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def backup_code_digest(code: str) -> str:
    normalized = "".join(code.split()).upper()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def generate_backup_codes(count: int = 10) -> list[str]:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return [
        "".join(secrets.choice(alphabet) for _ in range(5))
        + "-"
        + "".join(secrets.choice(alphabet) for _ in range(5))
        for _ in range(count)
    ]


def safe_return_path(candidate: str | None) -> str:
    if not candidate or not candidate.startswith("/") or candidate.startswith("//"):
        return "/"
    parsed = urlsplit(candidate)
    if parsed.scheme or parsed.netloc or "\\" in candidate or any(ord(char) < 32 for char in candidate):
        return "/"
    return candidate


def encrypt_totp_secret(secret: str) -> str:
    if not settings.totp_encryption_key:
        raise RuntimeError("TOTP_ENCRYPTION_KEY is not configured")
    return Fernet(settings.totp_encryption_key.encode("ascii")).encrypt(secret.encode("ascii")).decode("ascii")


def decrypt_totp_secret(encrypted_secret: str) -> str:
    if not settings.totp_encryption_key:
        raise RuntimeError("TOTP_ENCRYPTION_KEY is not configured")
    try:
        return Fernet(settings.totp_encryption_key.encode("ascii")).decrypt(encrypted_secret.encode("ascii")).decode("ascii")
    except InvalidToken:
        raise ValueError("Stored TOTP secret cannot be decrypted") from None


def make_totp_qr_data_url(provisioning_uri: str) -> str:
    image = qrcode.make(provisioning_uri)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + b64encode(buffer.getvalue()).decode("ascii")


def matching_totp_step(secret: str, code: str, *, now: float, last_used_step: int | None = None) -> int | None:
    code = "".join(code.split())
    if len(code) != 6 or not code.isdigit():
        return None
    totp = pyotp.TOTP(secret, digits=6, interval=30)
    current_step = int(now // 30)
    for step in range(current_step - 1, current_step + 2):
        if step <= (last_used_step if last_used_step is not None else -1):
            continue
        if secrets.compare_digest(totp.generate_otp(step), code):
            return step
    return None