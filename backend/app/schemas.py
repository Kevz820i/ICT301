from typing import Literal
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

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
    backup_codes_remaining: int


class ErrorResponse(BaseModel):
    detail: str