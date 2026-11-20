from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-based configuration. Secrets come from the environment or `.env`, never from code."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./medichain-dev.db"
    # Supabase Auth: legacy projects sign access tokens with a shared HS256 secret; newer
    # projects use asymmetric keys published as JWKS at {supabase_url}/auth/v1/.well-known/jwks.json.
    supabase_url: str | None = None
    supabase_jwt_secret: str | None = None
    jwt_audience: str = "authenticated"
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
