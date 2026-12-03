from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    workspace_dir: Path = ROOT / "workspace"
    artifacts_dir: Path = ROOT / "artifacts"
    templates_dir: Path = ROOT / "templates"
    npm_install_timeout: int = 900
    astro_build_timeout: int = 300
    keep_last_builds: int = 20
    api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
