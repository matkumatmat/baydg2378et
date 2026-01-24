from abc import ABC, abstractmethod

from app.application.user.otp.OtpDTO import (
    OtpResponseDTO,
    OtpValidationResultDTO,
    ResendOtpRequestDTO,
    SendOtpRequestDTO,
    ValidateOtpRequestDTO,
)


class IOtpManagement(ABC):
    @abstractmethod
    async def send_otp(self, request: SendOtpRequestDTO) -> OtpResponseDTO:
        pass

    @abstractmethod
    async def resend_otp(self, request: ResendOtpRequestDTO) -> OtpResponseDTO:
        pass

    @abstractmethod
    async def validate_otp(self, request: ValidateOtpRequestDTO) -> OtpValidationResultDTO:
        pass

    @abstractmethod
    async def check_rate_limit(
        self, device_fingerprint: str, time_window_seconds: int = 3600
    ) -> bool:
        pass

    @abstractmethod
    async def cleanup_expired_otps(self) -> int:
        pass
