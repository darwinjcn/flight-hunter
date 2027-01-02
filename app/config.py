# app/config.py — validación
from pydantic import field_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://flight:hunter2026@localhost:5432/flighthunter"
    REDIS_URL: str = "redis://localhost:6379/0"
    RAPIDAPI_KEY: str = ""
    SERPAPI_KEY: str = ""
    DEMO_MODE: bool = False
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    OLLAMA_MODEL: str = "qwen2.5:7b-instruct-q4_K_M"
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"

    @field_validator("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", mode="after")
    @classmethod
    def warn_empty_telegram(cls, v, info):
        if not v and not cls.model_fields.get("DEMO_MODE", False):
            import warnings
            warnings.warn(f"{info.field_name} is empty — Telegram alerts will fail")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
