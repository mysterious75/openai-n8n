from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI Automation Hub"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    # LLM Provider (openai | openrouter)
    LLM_PROVIDER: str = "openrouter"
    OPENAI_API_KEY: str = "sk-placeholder"
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TEMPERATURE: float = 0.3
    OPENAI_MAX_TOKENS: int = 4096

    # OpenRouter (OpenAI-compatible, free models available)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "google/gemma-2-9b-it:free"
    OPENROUTER_FALLBACK_MODELS: str = "microsoft/phi-3.5-mini-128k-instruct:free,mistralai/mistral-7b-instruct:free,meta-llama/llama-3.2-3b-instruct:free,qwen/qwen-2-7b-instruct:free"

    # Security
    API_SECRET_KEY: str = "change-me-in-production"
    JWT_SECRET: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Database
    DATABASE_URL: str = "sqlite:///./data/automation.db"

    # Email
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    # Slack
    SLACK_BOT_TOKEN: Optional[str] = None
    SLACK_CHANNEL: str = "#automation-alerts"

    # Google Sheets
    GOOGLE_SHEETS_CREDENTIALS_PATH: Optional[str] = None
    GOOGLE_SHEET_ID: Optional[str] = None

    # CRM
    CRM_API_URL: Optional[str] = None
    CRM_API_KEY: Optional[str] = None

    # n8n
    N8N_WEBHOOK_BASE_URL: str = "http://localhost:5678/webhook"
    N8N_API_KEY: Optional[str] = None

    # Notion
    NOTION_API_KEY: Optional[str] = None
    NOTION_DATABASE_ID: Optional[str] = None

    # Jira
    JIRA_URL: Optional[str] = None
    JIRA_EMAIL: Optional[str] = None
    JIRA_API_TOKEN: Optional[str] = None
    JIRA_PROJECT_KEY: Optional[str] = None

    # Sentry
    SENTRY_DSN: Optional[str] = None

    class Config:
        env_file = ".env" if __import__("os").path.exists(".env") else "../.env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
