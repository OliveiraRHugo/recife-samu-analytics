from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SAMU_",
        extra="ignore",
    )

    ckan_base_url: str = "https://dados.recife.pe.gov.br/api/3/action"
    ckan_organization: str = "secretaria-de-saude"
    ckan_tag: str = "samu"
    bronze_dir: Path = Path("data/bronze")
    state_file: Path = Path("data/bronze/_ingestion_state.json")
    request_timeout_seconds: float = 30.0
