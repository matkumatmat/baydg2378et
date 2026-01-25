from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.application.utils.DateTime import DateTimeConverter
from app.domain.session.SessionDomain import SessionDomain
from app.application.user.session.ISessionRepository import ISessionRepository

class DatabaseSessionRepository(ISessionRepository):
    def __init__(
        self,
        db_session : AsyncSession
    ):
        self._db_session = db_session

    async def save(
        self,
        Session_domain: SessionDomain
        ) -> None:
    from app.infrastructure.orm.models.SessionModel import SessionModel

    session_model = SessionModel(
        id=Session_domain.id,
        identifier=Session_domain.identifier,
        ip_address=Session_domain.ip_address,
        created_at=Session_domain.created_at,
        expired_at=Session_domain.expired_at,
        session_type=Session_domain.session_type.value,
        status=Session_domain.status.value,
        user_id=Session_domain.user_id,
        payload=Session_domain.payload
    )
    self._db_session.add(session_model)
    await self._db_session.commit()

    async def get_by_id(
        self,
        session_id: UUID
    ) -> SessionDomain | None:
        from app.infrastructure.orm.models.SessionModel import SessionModel
        stmt - select(
            SessionModel
        ).where(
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
            session_type=model.session_type,
            status=model.status,
            user_id=model.user_id,
            payload=model.payload
        )
    
    async def delete(
        self,
        session_id: UUID
    ) -> None:
        from app.infrastructure.orm.models.SessionModel import SessionModel
        stmt = select(SessionModel).where(
            SessionModel.id == session_id,
            SessionModel._deleted_at.is_(None)
        )
        result = await self._db_session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            model._deleted_at = DateTimeConverter.now_utc()
            self._db_session.add(model)
            await self._db_session.commit()
    