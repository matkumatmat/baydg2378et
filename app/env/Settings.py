from pydantic_settings import BaseSettings

class JWTSettings(BaseSettings):
    secret_key: str = "secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

class CryptoSettings(BaseSettings):
    salt: str = "salt"

class DatabaseSettings(BaseSettings):
    url: str = "sqlite+aiosqlite:///:memory:"

class RedisSettings(BaseSettings):
    url: str = "redis://localhost:6379"

class ServerSettings(BaseSettings):
    host: str = "127.0.0.1"
    port: int = 8000
