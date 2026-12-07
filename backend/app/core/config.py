from functools import lru_cache
from typing import List, Dict
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "MediChain AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./medichain_dev.db"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Authentication
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # AI Configuration
    FORECAST_HORIZONS: List[int] = [7, 14, 30, 60, 90]
    PROTECTED_DAYS_OF_SUPPLY: int = 7
    MAX_TRANSPORT_HOURS: int = 72
    STOCKOUT_RISK_THRESHOLDS: Dict[str, int] = {
        "critical": 80,
        "high": 60,
        "medium": 40,
        "low": 20,
    }

    # Simulation
    SIMULATION_MAX_DURATION_DAYS: int = 90
    SIMULATION_CLEANUP_HOURS: int = 24

    # File Upload
    MAX_CSV_SIZE_MB: int = 10

    # External Services (Optional)
    SENTRY_DSN: str = ""
    DATADOG_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()