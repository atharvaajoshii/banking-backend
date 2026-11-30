"""Centralised application settings."""

from uuid import UUID

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BankCore"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str | None = None

    # Auth
    jwt_secret_key: str = "development-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # AI
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    # Dev tenant IDs (used as defaults when headers are omitted)
    dev_bank_a_tenant_id: UUID = UUID("11111111-1111-1111-1111-111111111111")
    dev_bank_b_tenant_id: UUID = UUID("22222222-2222-2222-2222-222222222222")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
