from abc import ABC, abstractmethod
from uuid import UUID
from datetime import datetime

from app.domain.session.SessionDomain import SessionDomain


class ISessionRepository(ABC):
    @abstractmethod
    async def get_by_id(self, session_id: UUID) -> SessionDomain | None:
        pass

    @abstractmethod
    async def save(self, session: SessionDomain) -> None:
        pass

    @abstractmethod
    async def delete(self, session_id: UUID) -> None:
        pass

    @abstractmethod
    async def find_active_sessions_by_user(self, user_id: UUID) -> list[SessionDomain]:
        pass

    @abstractmethod
    async def find_all_sessions_by_user(
        self,
        user_id: UUID,
        include_revoked: bool = False,
        include_expired: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[SessionDomain]:
        pass

    @abstractmethod
    async def count_active_sessions_by_user(self, user_id: UUID) -> int:
        pass

    @abstractmethod
    async def get_session_statistics_by_user(self, user_id: UUID) -> dict:
        pass

    @abstractmethod
    async def update_last_activity(self, session_id: UUID, timestamp: datetime) -> None:
        pass

    @abstractmethod
    async def revoke_all_except(self, user_id: UUID, except_session_id: UUID) -> int:
        pass
