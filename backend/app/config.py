"""Application settings, loaded from environment variables / .env."""
from pydantic import model_validator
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
    # When true, /apply rejects requests without a verified OTP challenge. Turn on once the
    # UI has an OTP step (off by default so existing flows keep working).
    OTP_REQUIRED_FOR_APPLY: bool = False

    # --- Rate limiting (in-memory, per process) ---
    RATE_LIMITS_ENABLED: bool = True

    # --- Notifications ---
    NOTIFICATION_WORKER_POLL_SECONDS: int = 10
    NOTIFICATION_MAX_RETRIES: int = 5

    # --- Booking ---
    BOOKING_SLOT_DURATION_MINUTES: int = 30
    BOOKING_CANCEL_CUTOFF_HOURS: int = 2
    MAX_FUTURE_BOOKINGS_PER_PROFILE: int = 3
    OFFICER_WORK_START_HOUR: int = 10
    OFFICER_WORK_END_HOUR: int = 17

    # --- Chat assistant ---
    CHAT_MAX_QUESTIONS: int = 8
    CHAT_CONVERSATION_EXPIRY_MINUTES: int = 30
    CHAT_MAX_REPLY_LENGTH: int = 500  # applies to LLM-written text
    CHAT_MAX_SYSTEM_REPLY_LENGTH: int = 1500  # templated lists (applications, slots)
    CHAT_HISTORY_WINDOW: int = 20
    CHAT_MAX_MESSAGE_LENGTH: int = 1000

    @model_validator(mode="after")
    def _require_secrets_outside_development(self):
        if self.ENVIRONMENT not in ("development", "testing") and not self.OTP_HMAC_KEY:
            raise ValueError("OTP_HMAC_KEY is required outside development")
        return self


settings = Settings()
