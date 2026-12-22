from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./veriskill.db"
    migration_database_url: str | None = None
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = "dev-secret-change-me"
    fernet_key: str | None = None
    bcrypt_rounds: int = 12
    access_token_minutes: int = 30
    refresh_token_days: int = 7
    reset_token_minutes: int = 30

    cors_origins: str = "http://localhost:3000"
    frontend_url: str = "http://localhost:3000"

    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5-5"
    ai_timeout_seconds: int = 30

    github_client_id: str | None = None
    github_client_secret: str | None = None
    github_redirect_uri: str = "http://localhost:3000/student/skills"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@veriskill.local"

    s3_endpoint_url: str | None = None
    s3_bucket: str = "veriskill"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_region: str = "ap-south-1"
    local_storage_dir: str = "./storage"

    import_async_threshold: int = 200
    min_group_size: int = 10  # aggregate groups smaller than this are suppressed for university views

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
