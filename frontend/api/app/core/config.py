"""Application settings and environment configuration."""
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables."""

    APP_NAME: str = "EduPredict AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    UNIVERSITY_NAME: str = "Apex Institute of Technology"

    # Database: Neon PostgreSQL in production via DATABASE_URL, SQLite only for local dev/test
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'edupredict_dev.db').as_posix()}"
    POSTGRES_URL: str | None = None

    # Security / Auth
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    COOKIE_NAME: str = "edupredict_session"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # ML Configuration
    ML_MODEL_DIR: str = str(PROJECT_ROOT / "ml" / "saved_models")
    ML_HIGH_RISK_THRESHOLD: float = 0.55
    ML_MEDIUM_RISK_THRESHOLD: float = 0.30

    # Reports & Uploads
    MAX_CSV_UPLOAD_MB: int = 10

    model_config = SettingsConfigDict(
        env_file=[str(PROJECT_ROOT / ".env"), str(BASE_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def normalized_database_url(self) -> str:
        """Normalize postgres:// URLs from Vercel/Neon to SQLAlchemy psycopg3 driver."""
        url = self.DATABASE_URL.strip()
        if url.startswith("sqlite:") and self.POSTGRES_URL:
            url = self.POSTGRES_URL.strip()
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://") and "+psycopg" not in url:
            url = "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def is_postgres(self) -> bool:
        return self.normalized_database_url.startswith("postgresql")


settings = Settings()
