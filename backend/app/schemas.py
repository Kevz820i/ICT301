from datetime import datetime
from typing import Literal
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


COMMON_PASSWORDS = {
    "password",
    "password123",
    "password123456",
    "123456789",
    "qwerty",
    "letmein",
    "welcome",
    "admin123",
}


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=72)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required")
        return value

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        requirements = (
            (r"[a-z]", "at least one lowercase letter"),
            (r"[A-Z]", "at least one uppercase letter"),
            (r"[0-9]", "at least one number"),
            (r"[^A-Za-z0-9\s]", "at least one special character"),
        )
        for pattern, description in requirements:
            if not re.search(pattern, value):
                raise ValueError(f"Password must contain {description}")
        return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=72)
    return_to: str | None = Field(default=None, max_length=2048)


class TotpCodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    method: Literal["authenticator", "backup"] = "authenticator"


class DisableTotpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=72)
    code: str = Field(min_length=6, max_length=12)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    is_active: bool


class AuthStateResponse(UserResponse):
    totp_enabled: bool
    totp_reenrollment_required: bool
    backup_codes_remaining: int


class AdminTotpResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr


class ErrorResponse(BaseModel):
    detail: str


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None


class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=12, max_length=72)
    confirm_password: str = Field(min_length=12, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        normalized = value.strip().lower()
        if normalized in COMMON_PASSWORDS:
            raise ValueError("Password is too commonly used")
        return value

    @model_validator(mode="after")
    def passwords_match_and_change(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Password confirmation does not match")
        if self.new_password == self.current_password:
            raise ValueError("New password must differ from the current password")
        return self


class ProfileResponse(BaseModel):
    id: int
    name: str | None
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    last_sign_in_at: datetime | None


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    code: str = Field(min_length=6, max_length=12)
    new_password: str = Field(min_length=12, max_length=72)
    confirm_password: str = Field(min_length=12, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_reset_password(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        if value.strip().lower() in COMMON_PASSWORDS:
            raise ValueError("Password is too commonly used")
        return value

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Password confirmation does not match")
        return self