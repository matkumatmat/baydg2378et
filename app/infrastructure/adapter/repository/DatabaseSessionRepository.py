from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.application.utils.DateTime import DateTimeConverter
from app.domain.session.SessionDomain import SessionDomain
from app.application.user.session.ISessionRepository import ISessionRepository
from app.domain.factory.object.ValueObject import SessionType, SessionStatus
from app.infrastructure.orm.models.SessionModel import SessionModel

class DatabaseSessionRepository(ISessionRepository):
    def __init__(self, db_session: AsyncSession):
        self._db_session = db_session

    async def save(self, session_domain: SessionDomain) -> None:
        model = SessionModel(
            id=session_domain.id,
            identifier=session_domain.identifier,
            ip_address=session_domain.ip_address,
            created_at=session_domain.created_at,
            expired_at=session_domain.expired_at,
            session_type=session_domain.session_type.value,
            status=session_domain.status.value,
            user_id=session_domain.user_id,
            payload=session_domain.payload
        )
        self._db_session.add(model)

    async def get_by_id(self, session_id: UUID) -> SessionDomain | None:
        stmt = select(SessionModel).where(
            SessionModel.id == session_id,
            SessionModel._deleted_at.is_(None)
        )
        result = await self._db_session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return None
        return SessionDomain(
            id=model.id,
            identifier=model.identifier,
            ip_address=model.ip_address,
            created_at=model.created_at,
            expired_at=model.expired_at,
            session_type=SessionType(model.session_type),
            status=SessionStatus(model.status),
            user_id=model.user_id,
            payload=model.payload
        )
    
    async def delete(self, session_id: UUID) -> None:
        stmt = select(SessionModel).where(
            SessionModel.id == session_id,
            SessionModel._deleted_at.is_(None)
        )
        result = await self._db_session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            model._deleted_at = DateTimeConverter.now_utc()
