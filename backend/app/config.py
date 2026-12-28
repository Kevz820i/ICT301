from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: Literal["development", "production"] = "development"
    database_url: str = "postgresql+psycopg://ict301:ict301_local_only@localhost:5432/ict301"
    frontend_origin: str = "http://localhost:5173"
    cookie_secure: bool = False
    session_cookie_name: str = "ict301_session"
    csrf_cookie_name: str = "ict301_csrf"
    totp_encryption_key: str | None = None
    knowledge_base_provider: Literal["local", "aws"] = "local"
    knowledge_base_storage_dir: Path = Path(".local-data/knowledge-base")
    knowledge_base_aws_region: str | None = None
    knowledge_base_s3_bucket: str | None = None
    knowledge_base_id: str | None = None
    knowledge_base_data_source_id: str | None = None

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    @model_validator(mode="after")
    def validate_auth_configuration(self):
        if self.environment == "production" and not self.totp_encryption_key:
            raise ValueError("TOTP_ENCRYPTION_KEY is required in production")
        if self.environment == "production" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be enabled in production")
        if self.totp_encryption_key:
            try:
                Fernet(self.totp_encryption_key.encode("ascii"))
            except (UnicodeEncodeError, ValueError):
                raise ValueError("TOTP_ENCRYPTION_KEY must be a valid Fernet key") from None
        return self


settings = Settings()