from uuid import UUID
from datetime import datetime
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
        # Check if exists (Fix: Use upsert logic required for verify_otp)
        stmt = select(SessionModel).where(SessionModel.id == session_domain.id)
        result = await self._db_session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # Update existing - essential for verify_otp which updates payload["verified"]
            existing.status = session_domain.status.value
            existing.payload = session_domain.payload

            # Update other fields if necessary
            existing.identifier = session_domain.identifier
            existing.ip_address = session_domain.ip_address
            existing.created_at = session_domain.created_at
            existing.expired_at = session_domain.expired_at
            existing.session_type = session_domain.session_type.value
            existing.user_id = session_domain.user_id

        else:
            # Create new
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
        return self._to_domain(model)

    async def delete(self, session_id: UUID) -> None:
        stmt = select(SessionModel).where(
            SessionModel.id == session_id,
            SessionModel._deleted_at.is_(None)
        )
        result = await self._db_session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            model._deleted_at = DateTimeConverter.now_utc()

    # Abstract methods implementations (stubs to satisfy ISessionRepository instantiation)
    async def find_active_sessions_by_user(self, user_id: UUID) -> list[SessionDomain]:
        raise NotImplementedError("Not implemented in this context")

    async def find_all_sessions_by_user(
        self,
        user_id: UUID,
        include_revoked: bool = False,
        include_expired: bool = False,
        limit: int | None = None,
        offset: int | None = None
    ) -> list[SessionDomain]:
        raise NotImplementedError("Not implemented in this context")

    async def count_active_sessions_by_user(self, user_id: UUID) -> int:
        raise NotImplementedError("Not implemented in this context")

    async def get_session_statistics_by_user(self, user_id: UUID) -> dict:
        raise NotImplementedError("Not implemented in this context")

    async def update_last_activity(self, session_id: UUID, timestamp: datetime) -> None:
        pass # Optional update

    async def revoke_all_except(self, user_id: UUID, except_session_id: UUID) -> int:
        raise NotImplementedError("Not implemented in this context")

    def _to_domain(self, model: SessionModel) -> SessionDomain:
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
