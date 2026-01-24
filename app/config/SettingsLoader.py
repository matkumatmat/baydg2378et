import os
from pathlib import Path

from app.env.Settings import Settings
from app.domain.settings.ServerConfig import ServerConfig


class SettingsLoader:
    @staticmethod
    def load() -> Settings:
        environment = os.getenv("ENVIRONMENT", "development").lower()

        env_file_map = {
            "development": "app/env/.env.development",
            "production": "app/env/.env.production",
        }

        env_file = env_file_map.get(environment, "app/env/.env.development")
        env_path = Path(env_file)

        if not env_path.exists():
            env_file = ".env"

        return Settings(_env_file=env_file)

    @staticmethod
    def load_server_config() -> ServerConfig:
        settings = SettingsLoader.load()
        return settings.to_server_config()
