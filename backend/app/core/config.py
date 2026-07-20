"""Configuration centrale de l'application (variables d'environnement)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FuelPilot API"
    api_v1_prefix: str = ""

    # sqlite:///./fuelpilot.db fonctionne aussi pour un démarrage rapide
    database_url: str = "postgresql+psycopg://fuelpilot:fuelpilot@localhost:5432/fuelpilot"

    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 30  # 30 jours pour le MVP

    seed_products: bool = True

    # Strava OAuth (créer une app sur https://www.strava.com/settings/api,
    # avec "localhost" comme Authorization Callback Domain en dev).
    strava_client_id: str = ""
    strava_client_secret: str = ""
    strava_redirect_uri: str = "http://localhost:8000/integrations/strava/callback"


@lru_cache
def get_settings() -> Settings:
    return Settings()
