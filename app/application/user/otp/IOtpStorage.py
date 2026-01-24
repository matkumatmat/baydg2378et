from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID


class IOtpStorage(ABC):
    @abstractmethod
    async def store_otp(
        self,
        session_id: UUID,
        otp_code: str,
        provider_type: str,
        provider_value: str,
        expires_at: datetime,
        ttl_seconds: int,
    ) -> bool:
        pass

    @abstractmethod
    async def get_otp(self, session_id: UUID) -> dict[str, str | None] | None:
        pass

    @abstractmethod
    async def validate_otp(self, session_id: UUID, otp_code: str) -> bool:
        pass

    @abstractmethod
    async def mark_otp_used(self, session_id: UUID) -> bool:
        pass

    @abstractmethod
    async def is_otp_used(self, session_id: UUID) -> bool:
        pass

    @abstractmethod
    async def increment_otp_retry(self, session_id: UUID) -> int:
        pass

    @abstractmethod
    async def get_otp_retry_count(self, session_id: UUID) -> int:
        pass

    @abstractmethod
    async def delete_otp(self, session_id: UUID) -> bool:
        pass

    @abstractmethod
    async def reset_otp(
        self,
        session_id: UUID,
        new_otp_code: str,
        expires_at: datetime,
        ttl_seconds: int,
    ) -> bool:
        pass

    @abstractmethod
    async def get_otp_by_fingerprint_rate_limit(
        self, device_fingerprint: str, time_window_seconds: int
    ) -> int:
        pass
