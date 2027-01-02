from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://flight:hunter2026@localhost:5432/flighthunter"
    REDIS_URL: str = "redis://localhost:6379/0"
    SERPAPI_KEY: str = ""
    DEMO_MODE: bool = False
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    OLLAMA_MODEL: str = "qwen2.5:7b-instruct-q4_K_M"
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"

    @model_validator(mode="after")
    def warn_empty_telegram(self):
        if not self.DEMO_MODE and (not self.TELEGRAM_BOT_TOKEN or not self.TELEGRAM_CHAT_ID):
            import warnings
            warnings.warn(
                "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is empty — Telegram alerts will fail",
                stacklevel=2,
            )
        return self

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()