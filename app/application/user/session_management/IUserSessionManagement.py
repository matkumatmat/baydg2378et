from abc import ABC, abstractmethod
from uuid import UUID
from app.application.user.session_management.SessionManagementDTO import (
    SessionDetailDTO,
    SessionHistoryDTO,
    SessionAnalyticsDTO
)

class IUserSessionManagement(ABC):
    @abstractmethod
    async def revoke_session(self, session_id: UUID, user_id: UUID) -> None:
        pass

    @abstractmethod
    async def revoke_all_user_sessions(self, user_id: UUID) -> int:
        pass

    @abstractmethod
    async def get_user_sessions(
        self, user_id: UUID, active_only: bool = True
    ) -> list[SessionDetailDTO]:
        pass

    @abstractmethod
    async def get_session_detail(
        self, session_id: UUID, user_id: UUID
    ) -> SessionDetailDTO:
        pass

    @abstractmethod
    async def revoke_all_except_current(
        self, user_id: UUID, current_session_id: UUID
    ) -> int:
        pass

    @abstractmethod
    async def get_session_history(
        self, user_id: UUID, limit: int = 50, offset: int = 0
    ) -> list[SessionHistoryDTO]:
        pass

    @abstractmethod
    async def get_session_analytics(self, user_id: UUID) -> SessionAnalyticsDTO:
        pass
