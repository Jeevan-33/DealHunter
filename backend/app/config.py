"""Application settings, read from environment variables and backend/.env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
INSECURE_SECRET = "dev-only-insecure-secret-change-me-please-32b"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_env: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'dealhunter.db').as_posix()}"

    jwt_secret: str = INSECURE_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    auth_rate_limit_per_minute: int = 10
    search_rate_limit_per_minute: int = 20

    demo_mode: bool = True
    allow_demo_simulation: bool = True
    demo_data_path: str = str(PROJECT_DIR / "data" / "demo_products.json")

    serpapi_api_key: str = ""
    serpapi_base_url: str = "https://serpapi.com/search.json"
    serpapi_country: str = "in"

    serper_api_key: str = ""

    marketplace_feed_url: str = ""
    marketplace_feed_api_key: str = ""
    marketplace_feed_name: str = "partner-feed"

    llm_enabled: bool = True
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    llm_timeout_seconds: float = 45.0
    ollama_vision_model: str = "qwen2.5vl:3b"
    vision_timeout_seconds: float = 180.0

    redis_url: str = ""
    cache_ttl_seconds: int = 900

    provider_timeout_seconds: float = 15.0
    provider_max_retries: int = 2
    agent_max_steps: int = 20

    scheduler_enabled: bool = True
    price_check_interval_minutes: int = 360

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.app_env == "production" and (
        settings.jwt_secret == INSECURE_SECRET or len(settings.jwt_secret) < 32
    ):
        raise RuntimeError("JWT_SECRET must be set to a random value of 32+ characters in production.")
    return settings
