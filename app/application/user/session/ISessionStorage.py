from abc import ABC, abstractmethod
from uuid import UUID


class ISessionStorage(ABC):
    @abstractmethod
    async def create_session(
        self,
        session_id: UUID,
        purpose: str,
        user_data: dict[str, str | None],
        device_fingerprint: str | None,
        ip_address: str | None,
        user_agent: str | None,
        ttl_seconds: int,
    ) -> UUID:
        pass

    @abstractmethod
    async def get_session(self, session_id: UUID) -> dict[str, str | None] | None:
        pass

    @abstractmethod
    async def validate_session(
        self, session_id: UUID, expected_purpose: str | None = None
    ) -> bool:
        pass

    @abstractmethod
    async def update_session_retry_count(self, session_id: UUID, increment: int = 1) -> int:
        pass

    @abstractmethod
    async def get_session_retry_count(self, session_id: UUID) -> int:
        pass

    @abstractmethod
    async def revoke_session(self, session_id: UUID) -> bool:
        pass

    @abstractmethod
    async def extend_session_ttl(self, session_id: UUID, additional_seconds: int) -> bool:
        pass

    @abstractmethod
    async def get_session_by_fingerprint(
        self, device_fingerprint: str, purpose: str
    ) -> UUID | None:
        pass
