import redis.asyncio as redis

from app.env.Settings import RedisSettings


class RedisConnection:
    def __init__(self, settings: RedisSettings):
        self._settings = settings
        self._client: redis.Redis | None = None

    async def initialize(self) -> None:
        self._client = redis.from_url(
            str(self._settings.redis_url),
            max_connections=self._settings.max_connections,
            decode_responses=self._settings.decode_responses,
            encoding="utf-8",
        )

    async def get_client(self) -> redis.Redis:
        if self._client is None:
            raise RuntimeError("Redis connection not initialized. Call initialize() first.")
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.close()
