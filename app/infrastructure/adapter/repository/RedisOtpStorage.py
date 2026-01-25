import json
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional
from app.application.user.otp.IOtpStorage import IOtpStorage
from app.config.redis.RedisConnection import RedisConnection

class RedisOtpStorage(IOtpStorage):
    def __init__(self, redis_client):
        # Expecting the actual Redis client
        self._redis = redis_client

    async def store_otp(
        self,
        session_id: UUID,
        otp_code: str,
        provider_type: str,
        provider_value: str,
        expires_at: datetime,
        ttl_seconds: int,
    ) -> bool:
        data = {
            "otp_code": otp_code,
            "provider_type": provider_type,
            "provider_value": provider_value,
            "expires_at": expires_at.isoformat(),
            "retry_count": 0,
            "is_used": False
        }
        
        try:
            # Fix: Serialize dictionary to JSON string
            await self._redis.set(
                f"otp:{session_id}", 
                json.dumps(data),
                ex=ttl_seconds
            )
            return True
        except Exception:
            return False

    async def get_otp(self, session_id: UUID) -> Optional[dict]:
        data_json = await self._redis.get(f"otp:{session_id}")

        if not data_json:
            return None

        # Parse JSON string back to dict
        if isinstance(data_json, str):
            data = json.loads(data_json)
        else:
            data = json.loads(data_json.decode('utf-8'))

        if data and "expires_at" in data:
            # Check expiration (Use UTC)
            expires_at = datetime.fromisoformat(data["expires_at"])
            if datetime.now(timezone.utc) > expires_at:
                await self._redis.delete(f"otp:{session_id}")
                return None
        return data

    async def validate_otp(self, session_id: UUID, otp_code: str) -> bool:
        data = await self.get_otp(session_id)
        if not data:
            return False
        
        stored_code = data.get("otp_code")
        if stored_code != otp_code:
            return False
        
        # Check if already used
        if data.get("is_used", False):
            return False
        
        return True

    async def mark_otp_used(self, session_id: UUID) -> bool:
        data = await self.get_otp(session_id)
        if not data:
            return False
        
        data["is_used"] = True
        ttl = await self._redis.ttl(f"otp:{session_id}")
        # Serialize back to string
        await self._redis.set(f"otp:{session_id}", json.dumps(data), ex=ttl)
        return True

    async def is_otp_used(self, session_id: UUID) -> bool:
        data = await self.get_otp(session_id)
        return data.get("is_used", False) if data else False

    async def increment_otp_retry(self, session_id: UUID) -> int:
        data = await self.get_otp(session_id)
        if not data:
            return 0
        
        data["retry_count"] = data.get("retry_count", 0) + 1
        ttl = await self._redis.ttl(f"otp:{session_id}")
        # Serialize back to string
        await self._redis.set(f"otp:{session_id}", json.dumps(data), ex=ttl)
        return data["retry_count"]

    async def get_otp_retry_count(self, session_id: UUID) -> int:
        data = await self.get_otp(session_id)
        return data.get("retry_count", 0) if data else 0

    async def delete_otp(self, session_id: UUID) -> bool:
        try:
            await self._redis.delete(f"otp:{session_id}")
            return True
        except Exception:
            return False

    async def reset_otp(
        self,
        session_id: UUID,
        new_otp_code: str,
        expires_at: datetime,
        ttl_seconds: int,
    ) -> bool:
        data = await self.get_otp(session_id)
        if not data:
            return False
        
        data.update({
            "otp_code": new_otp_code,
            "expires_at": expires_at.isoformat(),
            "retry_count": 0,
            "is_used": False
        })
        
        # Serialize back to string
        await self._redis.set(f"otp:{session_id}", json.dumps(data), ex=ttl_seconds)
        return True

    async def get_otp_by_fingerprint_rate_limit(
        self, device_fingerprint: str, time_window_seconds: int
    ) -> int:
        # Count OTP requests in time window
        key = f"otp_rate:{device_fingerprint}"
        count = await self._redis.incr(key)
        if count == 1:
            await self._redis.expire(key, time_window_seconds)
        return count
