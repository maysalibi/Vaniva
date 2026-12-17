
from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env from project root / current working directory.
load_dotenv(Path.cwd() / ".env")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

def _default_data_dir() -> Path:
    # Prefer workspace-local data dir for dev; can be overridden.
    return Path(os.getenv("VANIVA_DATA_DIR", Path.cwd() / "data")).resolve()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Vaniva"
    host: str = os.getenv("VANIVA_HOST", "127.0.0.1")
    port: int = int(os.getenv("VANIVA_PORT", "8000"))
    debug: bool = os.getenv("VANIVA_DEBUG", "false").lower() == "true"

    data_dir: Path = _default_data_dir()
    db_path: Path | None = None

    # AI (OpenAI-compatible). No key is stored in code.
    ai_api_key: str = os.getenv("VANIVA_AI_API_KEY", "")
    ai_base_url: str = os.getenv("VANIVA_AI_BASE_URL", "https://api.openai.com/v1")
    ai_model: str = os.getenv("VANIVA_AI_MODEL", "gpt-4o-mini")
    ai_timeout_seconds: int = int(os.getenv("VANIVA_AI_TIMEOUT_SECONDS", "60"))

    # User defaults
    user_name: str = os.getenv("VANIVA_USER_NAME", "Marie")
    default_language: str = os.getenv("VANIVA_DEFAULT_LANGUAGE", "fr")
    wake_word: str = os.getenv("VANIVA_WAKE_WORD", "Hey Vaniva")
    weather_api_key: str = os.getenv("VANIVA_WEATHER_API_KEY", "")
    default_location: str = os.getenv("VANIVA_DEFAULT_LOCATION", "Tunis,TN")

    # Local auth token for device<->backend communication (generated on first run)
    local_auth_token_file: str = "local_auth.token"

    def model_post_init(self, __context):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if self.db_path is None:
            self.db_path = self.data_dir / "vaniva.db"

settings = Settings()
