"""Typed application settings, read once from environment variables or ``.env``."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every value the application reads from its environment."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: str = "INFO"
    database_url: str
    api_key: str = Field(min_length=16)
    data_root: Path = Path("data/raw")
    dataset_config_directory: Path = Path("configs/datasets")
    # Where to log forecasts. Empty turns it off.
    mlflow_tracking_uri: str = ""
    scenario_config_directory: Path = Path("configs/scenarios")


@lru_cache
def get_settings() -> Settings:
    """Return the settings, parsed only on the first call."""
    return Settings()  # type: ignore[call-arg]  # values come from the environment
