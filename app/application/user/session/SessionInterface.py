from abc import ABC, abstractmethod
from uuid import UUID
from app.domain.session.SessionDomain import SessionDomain

class ISessionRepository(ABC):
    @abstractmethod
    async def save(self, session: SessionDomain) -> None:
        pass

    @abstractmethod
    async def get_by_id(self, session_id: UUID) -> SessionDomain | None:
        pass

    @abstractmethod
    async def delete(self, session_id: UUID) -> None:
        pass

    