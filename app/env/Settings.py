from pydantic import PostgresDsn, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.factory.object.ValueObject import EnvirontmentType
from app.domain.settings.ServerConfig import ServerConfig


class DatabaseSettings(BaseSettings):
    database_url: PostgresDsn
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    echo: bool = False

    model_config = SettingsConfigDict(env_prefix="DATABASE__")


class RedisSettings(BaseSettings):
    redis_url: RedisDsn
    max_connections: int = 50
    decode_responses: bool = True

    model_config = SettingsConfigDict(env_prefix="REDIS__")


class JWTSettings(BaseSettings):
    secret_key: SecretStr
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30

    model_config = SettingsConfigDict(env_prefix="JWT__")


class CryptoSettings(BaseSettings):
    password_salt: SecretStr
    encryption_key: SecretStr

    model_config = SettingsConfigDict(env_prefix="CRYPTO__")


class ServerSettings(BaseSettings):
    environment: EnvirontmentType = EnvirontmentType.DEVELOPMENT
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    allowed_origins: list[str] = ["http://localhost:3000"]
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_prefix="SERVER__")


class Settings(BaseSettings):
    database: DatabaseSettings
    redis: RedisSettings
    jwt: JWTSettings
    crypto: CryptoSettings
    server: ServerSettings

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore"
    )

    def to_server_config(self) -> ServerConfig:
        return ServerConfig(
            environtment=self.server.environment,
            debug=self.server.debug,
            salter_key=self.crypto.password_salt.get_secret_value(),
            jwt_key=self.jwt.secret_key.get_secret_value(),
            hash_key=self.crypto.encryption_key.get_secret_value(),
        )
