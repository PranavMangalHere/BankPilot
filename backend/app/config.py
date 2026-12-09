"""Application settings, loaded from environment variables / .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    DATABASE_URL: str = "sqlite:///./bankpilot.db"
    # LLM provider is config-only: e.g. LLM_PROVIDER=openai, LLM_MODEL=gpt-4o.
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o"
    LLM_API_KEY: str | None = None
    LLM_BASE_URL: str | None = None  # OpenAI-compatible gateway URL, if not api.openai.com
    LLM_TIMEOUT_SECONDS: float = 30.0
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 5 * 1024 * 1024  # 5MB
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # --- Loan policy limits ---
    MAX_EXPOSURE_TO_INCOME_MULTIPLE: int = 10

    # --- OTP ---
    OTP_EXPIRY_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    OTP_HMAC_KEY: str | None = None

    # --- Notifications ---
    NOTIFICATION_WORKER_POLL_SECONDS: int = 10
    NOTIFICATION_MAX_RETRIES: int = 5

    # --- Booking ---
    BOOKING_SLOT_DURATION_MINUTES: int = 30
    BOOKING_CANCEL_CUTOFF_HOURS: int = 2
    MAX_FUTURE_BOOKINGS_PER_PROFILE: int = 3
    OFFICER_WORK_START_HOUR: int = 10
    OFFICER_WORK_END_HOUR: int = 17


settings = Settings()
