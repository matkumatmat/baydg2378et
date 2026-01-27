from uuid import UUID
from app.application.user.session_management.IUserSessionManagement import IUserSessionManagement
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.session_management.SessionManagementDTO import (
    SessionDetailDTO,
    SessionHistoryDTO,
    SessionAnalyticsDTO
)
from app.config.database.UnitOfWork import IUnitOfWork
from app.domain.factory.object.ValueObject import SessionStatus

class UserSessionManagementService(IUserSessionManagement):
    def __init__(
        self,
        session_repository: ISessionRepository,
        uow: IUnitOfWork
    ):
        self._session_repo = session_repository
        self._uow = uow

    async def revoke_session(self, session_id: UUID, user_id: UUID) -> None:
        session = await self._session_repo.get_by_id(session_id)

        if not session:
            return

        if session.user_id != user_id:
            raise ValueError("Session does not belong to user")

        await self._session_repo.delete(session_id)

    async def revoke_all_user_sessions(self, user_id: UUID) -> int:
        active_sessions = await self._session_repo.find_active_sessions_by_user(user_id)
        count = 0
        for session in active_sessions:
            await self._session_repo.delete(session.id)
            count += 1
        return count

    async def get_user_sessions(
        self, user_id: UUID, active_only: bool = True
    ) -> list[SessionDetailDTO]:
        if active_only:
            sessions = await self._session_repo.find_active_sessions_by_user(user_id)
        else:
            sessions = await self._session_repo.find_all_sessions_by_user(
                user_id,
                include_revoked=True,
                include_expired=True
            )

        return [SessionDetailDTO.from_domain(s) for s in sessions]

    async def get_session_detail(
        self, session_id: UUID, user_id: UUID
    ) -> SessionDetailDTO:
        session = await self._session_repo.get_by_id(session_id)

        if not session:
            raise ValueError("Session not found")

        if session.user_id != user_id:
            raise ValueError("Session does not belong to user")

        return SessionDetailDTO.from_domain(session)

    async def revoke_all_except_current(
        self, user_id: UUID, current_session_id: UUID
    ) -> int:
        count = await self._session_repo.revoke_all_except(user_id, current_session_id)
        await self._uow.commit()
        return count

    async def get_session_history(
        self, user_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[SessionHistoryDTO]:
        sessions = await self._session_repo.find_all_sessions_by_user(
            user_id,
            include_revoked=True,
            include_expired=True,
            limit=limit,
            offset=offset
        )

        return [SessionHistoryDTO.from_domain(s) for s in sessions]

    async def get_session_analytics(self, user_id: UUID) -> SessionAnalyticsDTO:
        stats = await self._session_repo.get_session_statistics_by_user(user_id)
        return SessionAnalyticsDTO.from_raw(stats)
