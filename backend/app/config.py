import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # The double-click launcher keeps private settings outside the project folder (MYBRAIN_ENV_FILE).
    model_config = SettingsConfigDict(env_file=os.environ.get("MYBRAIN_ENV_FILE", ".env"),
                                      env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./mybrain.db"

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "llama-3.3-70b-versatile"

    # ntfy (free push notifications): https://ntfy.sh
    ntfy_server: str = "https://ntfy.sh"
    ntfy_topic: str = ""
    ntfy_token: str = ""  # only needed for protected topics / self-hosted servers
    # Pushover (optional alternative)
    pushover_token: str = ""
    pushover_user: str = ""
    # Public URL of the web app; notifications open it when tapped (optional)
    app_url: str = ""

    app_password: str = "changeme"
    jwt_secret: str = "dev-secret-change-me"
    jwt_expire_days: int = 30
    cron_secret: str = "dev-cron-secret"

    # Comma-separated list of allowed browser origins (e.g. https://friend.github.io)
    frontend_origin: str = "http://localhost:5173"
    # "local" = APScheduler inside the app, "external" = GitHub Actions calls /api/cron/tick
    scheduler_mode: str = "local"

    timezone: str = "Africa/Cairo"
    default_currency: str = "EGP"

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @property
    def allowed_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip()]
        for local in ("http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173"):
            if local not in origins:
                origins.append(local)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
