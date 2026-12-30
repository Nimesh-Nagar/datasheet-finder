
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings, loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",            # ignore keys in .env we don't use yet
    )

    # DigiKey (OAuth2 client credentials)
    digikey_client_id: str
    digikey_client_secret: SecretStr

    # DigiKey locale: which regional site, language and currency prices come back in
    # Defaults matter: tests and CI run without a .env file. Override in .env if needed.
    digikey_locale_site: str = "IN"
    digikey_locale_language: str = "en"
    digikey_locale_currency: str = "INR"

    # Mouser (optional until we build that adapter)
    mouser_api_key: SecretStr | None = None

    # Application
    app_name: str = "Datasheet Finder"
    app_version: str = "0.1.0"
    app_description: str = "Find datasheets and reference manuals for electronic components."


@lru_cache
def get_settings() -> Settings:
    """Return the shared Settings instance (read .env once)."""
    return Settings()

