import json
from uuid import UUID
from datetime import datetime, timezone
from typing import Optional
from app.application.user.session.ISessionRepository import ISessionRepository
from app.config.redis.RedisConnection import RedisConnection
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType

class RedisSessionRepository(ISessionRepository):
    def __init__(self, redis_client):
        # Expecting the actual Redis client, not the connection wrapper
        self._redis = redis_client

    async def save(self, session: SessionDomain) -> None:
        data = {
            "id": str(session.id),
            "identifier": session.identifier,
            "ip_address": session.ip_address,
            "user_id": str(session.user_id) if session.user_id else None,
            "created_at": session.created_at.isoformat(),
            "expired_at": session.expired_at.isoformat(),
            "session_type": session.session_type.value,
            "status": session.status.value,
            "payload": json.dumps(session.payload) if session.payload else None
        }

        # Use timezone-aware UTC for calculation
        ttl = int((session.expired_at - datetime.now(timezone.utc)).total_seconds())
        if ttl > 0:
            # Fix: Serialize dictionary to JSON string
            await self._redis.set(f"session:{session.id}", json.dumps(data), ex=ttl)

    async def get_by_id(self, session_id: UUID) -> Optional[SessionDomain]:
        # Fix: Decode response if needed (but decode_responses=True in settings usually handles bytes->str)
        # However, we stored a JSON string, so we need to parse it.
        data_json = await self._redis.get(f"session:{session_id}")
        
        if not data_json:
            return None

        # Parse JSON string back to dict
        if isinstance(data_json, str):
            data = json.loads(data_json)
        else:
            # Fallback if bytes
            data = json.loads(data_json.decode('utf-8'))

        return SessionDomain(
            id=UUID(data["id"]),
            identifier=data["identifier"],
            ip_address=data["ip_address"],
            user_id=UUID(data["user_id"]) if data["user_id"] else None,
            created_at=datetime.fromisoformat(data["created_at"]),
            expired_at=datetime.fromisoformat(data["expired_at"]),
            session_type=SessionType(data["session_type"]),
            status=SessionStatus(data["status"]),
            payload=json.loads(data["payload"]) if data["payload"] else None
        )

    async def delete(self, session_id: UUID) -> None:
        await self._redis.delete(f"session:{session_id}")
