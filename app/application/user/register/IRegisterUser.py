from abc import ABC, abstractmethod
from uuid import UUID
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import OtpResponseDTO
from typing import Tuple

class IRegisterUser(ABC):
    @abstractmethod
    async def execute(
        self,
        request: RegisterUserRequestDTO,
        correlation_id: UUID | None = None
    ) -> Tuple[UUID, UUID]:  # Return (user_id, session_id)
        pass

    @abstractmethod
    async def verify_registration(
        self,
        user_id: UUID,
        session_id: UUID,
        otp_code: str,
        device_fingerprint: str | None = None
    ) -> None:
        pass

    @abstractmethod
    async def resend_verification_otp(
        self,
        user_id: UUID,
        via: str,
        device_fingerprint: str | None = None,
        ip_address: str | None = None
    ) -> OtpResponseDTO:
        pass