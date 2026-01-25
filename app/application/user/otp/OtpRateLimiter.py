import redis
from app.domain.factory.exception.RateLimitExceptions import TooManyRequestsException
from redis.asyncio import Redis
from app.domain.factory.object.ValueObject import OtpOperation

class OtpRateLimiter:
    def __init__(self, redis_client: redis.Redis, max_requests: int = 3, window_seconds: int = 900):
        self.redis = redis_client
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def check_rate_limit(self, identifier: str, operation: OtpOperation = OtpOperation.RESEND) -> None:
        key = f"{operation.value}:{identifier}"

        # incr does not accept 'ex', so we increment first
        count = await self.redis.incr(key)

        # If it's the first increment, set the expiry
        if count == 1:
            await self.redis.expire(key, self.window_seconds)

        if count > self.max_requests:
            remaining_ttl = await self.redis.ttl(key)
            retry_after = remaining_ttl if remaining_ttl > 0 else self.window_seconds
            # Use string representation for limit_type
            raise TooManyRequestsException(
                retry_after=retry_after,
                limit_type=operation.value.replace('_', ' ')
            )

    async def reset_rate_limit(self, identifier: str, operation: OtpOperation = OtpOperation.RESEND) -> None:
        key = f"{operation.value}:{identifier}"
        await self.redis.delete(key)
