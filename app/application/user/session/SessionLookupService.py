from uuid import UUID
import structlog
from app.application.user.session.ISessionRepository import ISessionRepository
from app.domain.session.SessionDomain import SessionDomain
from app.application.utils.DateTime import DateTimeProtocol

logger = structlog.get_logger()

class SessionLookupService(ISessionRepository):
    def __init__(
        self,
        redis_repo: ISessionRepository,
        db_repo: ISessionRepository,
        datetime_utils: DateTimeProtocol
    ):
        self._redis = redis_repo
        self._db = db_repo
        self._datetime = datetime_utils

    async def get_by_id(self, session_id: UUID) -> SessionDomain | None:
        # Try Redis first
        session = await self._redis.get_by_id(session_id)
        if session:
            return session

        # Try Database
        session = await self._db.get_by_id(session_id)
        if session:
            # Populate Redis (Cache-Aside)
            try:
                await self._redis.save(session)
            except Exception as e:
                # Log error but don't fail the request as per requirements
                logger.error("Failed to populate Redis cache", session_id=str(session_id), error=str(e))

            return session

        return None

    async def save(self, session: SessionDomain) -> None:
        # Save to Redis (Temporary)
        await self._redis.save(session)

        # Save to Database (Persist)
        await self._db.save(session)

    async def delete(self, session_id: UUID) -> None:
        await self._redis.delete(session_id)
        await self._db.delete(session_id)
