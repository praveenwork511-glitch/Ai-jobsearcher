"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Job Search Agent"
    environment: str = "development"
    debug: bool = False

    # Database (Supabase PostgreSQL + pgvector)
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ai_job_search"

    # Google Gemini API
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Embeddings
    embedding_model_name: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384

    # Auth / JWT
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
