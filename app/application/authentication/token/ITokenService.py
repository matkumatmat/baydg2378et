from abc import ABC, abstractmethod
from uuid import UUID


class ITokenService(ABC):
    @abstractmethod
    def generate_access_token(self, user_id: UUID, session_id: UUID) -> str:
        pass

    @abstractmethod
    def generate_refresh_token(self, user_id: UUID, session_id: UUID) -> str:
        pass

    @abstractmethod
    def validate_token(self, token: str) -> dict | None:
        pass
