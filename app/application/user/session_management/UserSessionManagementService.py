from uuid import UUID
from app.application.user.session_management.IUserSessionManagement import IUserSessionManagement
from app.application.user.session.ISessionRepository import ISessionRepository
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
            # Session already gone, effectively revoked
            return

        if session.user_id != user_id:
            raise ValueError("Session does not belong to user")

        # 1. Remove from Repository (Redis + DB)
        # Our repository "delete" implementation handles removing from Redis and soft-deleting in DB
        await self._session_repo.delete(session_id)

        # Or if we want to keep history but mark as REVOKED:
        # session.status = SessionStatus.REVOKED
        # await self._session_repo.save(session)
        # But for now, "delete" (soft delete in DB) is safer for security.

    async def revoke_all_user_sessions(self, user_id: UUID) -> int:
        # This would require a repository method `find_all_active_by_user`
        # which we currently don't have in ISessionRepository.
        # For this iteration, I will skip implementation or raise NotImplemented
        raise NotImplementedError("Revoke all sessions not yet supported by repository")
