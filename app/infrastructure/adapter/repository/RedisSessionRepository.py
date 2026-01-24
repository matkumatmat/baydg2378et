# app/infrastructure/repository/RedisSessionRepository.py

import json
from uuid import UUID
from datetime import datetime
from typing import Optional

from app.application.port.output.ISessionRepository import ISessionRepository
from app.config.redis.RedisClient import RedisClient
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType

class RedisSessionRepository(ISessionRepository):
    def __init__(self, redis_client: RedisClient):
        self._redis = redis_client

    async def save(self, session: SessionDomain) -> None:
        data = {
            "id": str(session.id),
            "identifier": session.identifier,
            "ip_address": session.ip_address,
            "user_id": str(session.user_id) if session.user_id else None,
            "created_at": session.created_at.isoformat(),
            "expired_at": session.expired_at.isoformat(),
            "status": session.status.value,
            "purpose": session.purpose.value,
            "payload": session.payload # Dict (flexible args/kwargs replacement)
        }

        now = datetime.now(session.created_at.tzinfo)
        ttl = int((session.expired_at - now).total_seconds())

        if ttl > 0:
            await self._redis.set(f"session:{session.id}", json.dumps(data), ex=ttl)

async def find_by_id(self, session_id: UUID) -> Optional[SessionDomain]:
        raw_data = await self._redis.get(f"session:{session_id}")
        
        if not raw_data:
            return None

        data = json.loads(raw_data)

        return SessionDomain(
            id=UUID(data["id"]),
            user_id=UUID(data["user_id"]) if data["user_id"] else None,
            device_fingerprint=data["device_fingerprint"],
            ip_address=data["ip_address"],
            created_at=datetime.fromisoformat(data["created_at"]),
            expires_at=datetime.fromisoformat(data["expires_at"]),
            Type=SessionType(data["Type"]),
            status=SessionStatus(data["status"]), 
            payload=data["payload"]
        )

async def delete(self, session_id: UUID) -> None:
    await self._redis.delete(f"session:{session_id}")