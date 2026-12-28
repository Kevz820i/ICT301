from datetime import datetime
import ipaddress
from html.parser import HTMLParser
from typing import Annotated, Literal
import re
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


MAX_URL_DOMAIN_SENDER_INPUT_CHARS = 2_000
_ACTIVE_CONTENT_TAGS = frozenset({"iframe", "object", "script", "style", "svg"})


class _InertTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self._suppressed_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in _ACTIVE_CONTENT_TAGS:
            self._suppressed_tags.append(tag.lower())

    def handle_endtag(self, tag: str) -> None:
        normalized_tag = tag.lower()
        if self._suppressed_tags and self._suppressed_tags[-1] == normalized_tag:
            self._suppressed_tags.pop()

    def handle_data(self, data: str) -> None:
        if not self._suppressed_tags:
            self.text.append(data)


def strip_active_content(value: str) -> str:
    parser = _InertTextParser()
    parser.feed(value)
    parser.close()
    return "".join(parser.text).strip()


def _validate_domain_name(host: str) -> None:
    if not host or any(character.isspace() for character in host):
        raise ValueError("Enter a valid URL or domain")
    try:
        ipaddress.ip_address(host)
        return
    except ValueError:
        pass

    try:
        ascii_host = host.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError as error:
        raise ValueError("Enter a valid URL or domain") from error
    labels = ascii_host.split(".")
    if (
        len(ascii_host) > 253
        or len(labels) < 2
        or any(
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            or re.fullmatch(r"[a-z0-9-]+", label) is None
            for label in labels
        )
    ):
        raise ValueError("Enter a valid URL or domain")


def _validate_url(value: str) -> str:
    if any(character.isspace() for character in value):
        raise ValueError("Enter a valid http or https URL")
    try:
        parts = urlsplit(value)
        hostname = parts.hostname
        parts.port
    except ValueError as error:
        raise ValueError("Enter a valid http or https URL") from error
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc or not hostname:
        raise ValueError("Enter a valid http or https URL")
    _validate_domain_name(hostname)
    return value


def _validate_bare_domain(value: str) -> str:
    if any(character.isspace() or character in "/?#@:" for character in value):
        raise ValueError("Enter a bare domain")
    _validate_domain_name(value)
    return value


class _URLDomainSenderCheckBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def enforce_total_input_length(cls, data: object) -> object:
        if isinstance(data, dict):
            total_characters = sum(
                len(value)
                for name, value in data.items()
                if name != "input_type" and isinstance(value, str)
            )
            if total_characters > MAX_URL_DOMAIN_SENDER_INPUT_CHARS:
                raise ValueError("Total check input must be 2,000 characters or fewer")
        return data


class URLCheckRequest(_URLDomainSenderCheckBase):
    input_type: Literal["url"]
    value: str = Field(min_length=1, max_length=MAX_URL_DOMAIN_SENDER_INPUT_CHARS)

    @field_validator("value", mode="before")
    @classmethod
    def remove_active_content(cls, value: object) -> object:
        return strip_active_content(value) if isinstance(value, str) else value

    @field_validator("value")
    @classmethod
    def validate_url_value(cls, value: str) -> str:
        return _validate_url(value)


class DomainCheckRequest(_URLDomainSenderCheckBase):
    input_type: Literal["domain"]
    value: str = Field(min_length=1, max_length=MAX_URL_DOMAIN_SENDER_INPUT_CHARS)

    @field_validator("value", mode="before")
    @classmethod
    def remove_active_content(cls, value: object) -> object:
        return strip_active_content(value) if isinstance(value, str) else value

    @field_validator("value")
    @classmethod
    def validate_domain_value(cls, value: str) -> str:
        return _validate_bare_domain(value)


class SenderCheckRequest(_URLDomainSenderCheckBase):
    input_type: Literal["sender"]
    sender_address: EmailStr
    display_name: str | None = Field(default=None, max_length=MAX_URL_DOMAIN_SENDER_INPUT_CHARS)
    reply_to: EmailStr | None = None

    @field_validator("display_name", "reply_to", mode="before")
    @classmethod
    def remove_optional_active_content(cls, value: object) -> object:
        if isinstance(value, str):
            return strip_active_content(value) or None
        return value

    @field_validator("sender_address", mode="before")
    @classmethod
    def remove_sender_active_content(cls, value: object) -> object:
        return strip_active_content(value) if isinstance(value, str) else value


URLDomainSenderCheckRequest = Annotated[
    URLCheckRequest | DomainCheckRequest | SenderCheckRequest,
    Field(discriminator="input_type"),
]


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


class EmailCheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_text: str = Field(min_length=20, max_length=20_000)

    @field_validator("email_text")
    @classmethod
    def validate_email_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Email text must not be empty")
        return value


class DetectionFindingResponse(BaseModel):
    warning_sign: str
    explanation: str


class DetectionLessonLinkResponse(BaseModel):
    id: int
    title: str
    slug: str
    link: str
    read: bool


class EmailCheckResponse(BaseModel):
    id: int
    created_at: datetime
    score: int
    risk_level: str
    findings: list[DetectionFindingResponse]
    result_source: Literal["rules"]
    lesson_links: list[DetectionLessonLinkResponse] = Field(default_factory=list)


class EmailDetectionHistoryItem(BaseModel):
    id: int
    created_at: datetime
    score: int
    risk_level: str
    warning_signs: list[str]
    result_source: Literal["rules"]


class EmailDetectionHistoryResponse(BaseModel):
    items: list[EmailDetectionHistoryItem]