from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    model_config = {"env_prefix": "DREAMQUEST_"}

    # App
    app_name: str = "DreamQuest"
    debug: bool = False

    # Database
    database_url: str = "dreamquest.db"

    # Auth
    jwt_secret: str = "dreamquest-dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 72

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Rate limiting
    rate_limit: str = "60/minute"

    # LLM Provider
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None

    # Game defaults
    default_provider: str = "openai"
    default_model: str = "gpt-4o"
    max_narrative_tokens: int = 1024
    max_history_context: int = 20  # messages to include as context

    # Character limits
    max_characters_per_user: int = 10
    max_active_sessions: int = 5
    max_inventory_slots: int = 20


settings = Settings()
