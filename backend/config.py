from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field

# Absolute path to .env so the backend finds it regardless of working directory
_ENV_FILE = Path(__file__).parent / ".env"


class Settings(BaseSettings):
    brightdata_api_token: str = Field(default="", env="BRIGHTDATA_API_TOKEN")
    brightdata_web_unlocker_zone: str = Field(default="", env="BRIGHTDATA_WEB_UNLOCKER_ZONE")
    telegram_bot_token: str = Field(default="", env="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", env="TELEGRAM_CHAT_ID")
    database_url: str = Field(default=f"sqlite:///{_ENV_FILE.parent / 'yad2bot.db'}", env="DATABASE_URL")
    backend_port: int = Field(default=8000, env="BACKEND_PORT")

    model_config = {"env_file": str(_ENV_FILE), "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
