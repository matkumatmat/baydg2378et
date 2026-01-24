from abc import ABC, abstractmethod
from uuid import UUID
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import OtpResponseDTO

class IRegisterUser(ABC):
    @abstractmethod
    async def execute(
        self,
        request: RegisterUserRequestDTO,
        correlation_id: UUID | None = None
        ) -> UUID:
        pass

    @abstractmethod
    async def verify_registration(
        self,
        user_id: UUID,
        session_id: UUID,
        otp_code: str
    ) -> None:
        pass

    @abstractmethod
    async def resend_verification_otp(
        self,
        user_id: UUID,
        via: str
        ) -> OtpResponseDTO:
        pass
    pass
