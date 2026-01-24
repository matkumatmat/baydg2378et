from abc import ABC, abstractmethod

from app.application.user.notification.NotificationDTO import (
    BulkNotificationResponseDTO,
    NotificationResponseDTO,
    SendBulkEmailRequestDTO,
    SendEmailRequestDTO,
    SendMarketingEmailRequestDTO,
    SendOtpEmailRequestDTO,
    SendOtpSmsRequestDTO,
    SendOtpWhatsAppRequestDTO,
    SendSmsRequestDTO,
    SendWhatsAppRequestDTO,
)


class INotificationService(ABC):
    @abstractmethod
    async def send_email(self, request: SendEmailRequestDTO) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_sms(self, request: SendSmsRequestDTO) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_whatsapp(
        self, request: SendWhatsAppRequestDTO
    ) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_otp_email(
        self, request: SendOtpEmailRequestDTO
    ) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_otp_sms(
        self, request: SendOtpSmsRequestDTO
    ) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_otp_whatsapp(
        self, request: SendOtpWhatsAppRequestDTO
    ) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_marketing_email(
        self, request: SendMarketingEmailRequestDTO
    ) -> NotificationResponseDTO:
        pass

    @abstractmethod
    async def send_bulk_email(
        self, request: SendBulkEmailRequestDTO
    ) -> BulkNotificationResponseDTO:
        pass
