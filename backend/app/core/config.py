from functools import lru_cache
from typing import List, Dict
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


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

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def validate_cors_origins(cls, v: List[str], info) -> List[str]:
        """Validate CORS origins - no wildcards allowed in production."""
        # Check if we're in production mode
        app_env = info.data.get("APP_ENV", "development") if info.data else "development"

        if app_env == "production":
            # In production, no wildcard origins allowed
            for origin in v:
                if origin == "*" or origin.endswith(".*"):
                    raise ValueError(
                        f"Wildcard CORS origin '{origin}' not allowed in production. "
                        "Specify exact origins like 'https://app.medichain.ai'"
                    )
            # Ensure HTTPS in production
            for origin in v:
                if not origin.startswith("https://"):
                    raise ValueError(
                        f"CORS origin '{origin}' must use HTTPS in production"
                    )
        return v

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

    # Supabase Configuration (Optional for local dev, required for hosted Supabase Auth/RLS)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    # Optional AI / LLM Provider Keys (AI Assistant works deterministically without these)
    LLM_PROVIDER: str = "auto"  # auto, groq, openai, anthropic, gemini, rule_based
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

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