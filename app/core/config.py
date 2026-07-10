from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, loaded from environment variables / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Application
    secret_key: str = "change-me-in-production-please"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Database
    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/social"

    # Email verification / cleanup
    email_verification_expire_hours: int = 24
    unverified_user_ttl_hours: int = 48

    # Celery / broker
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    # Admin technical handle
    admin_api_key: str = "super-secret-admin-key"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
