from uuid import UUID
from datetime import datetime, UTC
import structlog

from app.application.user.notification.INotificationService import INotificationService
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
from app.application.utils.UuidGenerator import UuidGenerator

logger = structlog.get_logger()


class LoggingNotificationService(INotificationService):
    def __init__(self):
        self._uuid_generator = UuidGenerator()

    async def send_email(self, request: SendEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending Email", recipient=request.recipient, subject=request.subject, notification_id=str(notification_id)
        )
        return self._create_response(notification_id, "email")

    async def send_sms(self, request: SendSmsRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending SMS", recipient=request.recipient, message=request.message, notification_id=str(notification_id)
        )
        return self._create_response(notification_id, "sms")

    async def send_whatsapp(self, request: SendWhatsAppRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending WhatsApp",
            recipient=request.recipient,
            message=request.message,
            notification_id=str(notification_id),
        )
        return self._create_response(notification_id, "whatsapp")

    async def send_otp_email(self, request: SendOtpEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending OTP Email",
            recipient=request.recipient,
            otp_code=request.otp_code,
            validation_url=request.validation_url,
            notification_id=str(notification_id),
        )
        return self._create_response(notification_id, "email")

    async def send_otp_sms(self, request: SendOtpSmsRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending OTP SMS",
            recipient=request.recipient,
            otp_code=request.otp_code,
            validation_url=request.validation_url,
            notification_id=str(notification_id),
        )
        return self._create_response(notification_id, "sms")

    async def send_otp_whatsapp(self, request: SendOtpWhatsAppRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending OTP WhatsApp",
            recipient=request.recipient,
            otp_code=request.otp_code,
            validation_url=request.validation_url,
            notification_id=str(notification_id),
        )
        return self._create_response(notification_id, "whatsapp")

    async def send_marketing_email(self, request: SendMarketingEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = self._uuid_generator.generate()
        logger.info(
            "Sending Marketing Email",
            recipient=request.recipient,
            campaign_id=request.campaign_id,
            notification_id=str(notification_id),
        )
        return self._create_response(notification_id, "email")

    async def send_bulk_email(self, request: SendBulkEmailRequestDTO) -> BulkNotificationResponseDTO:
        notification_ids = []
        for recipient in request.recipients:
            notification_id = self._uuid_generator.generate()
            notification_ids.append(notification_id)
            logger.info(
                "Sending Bulk Email", recipient=recipient, subject=request.subject, notification_id=str(notification_id)
            )

        return BulkNotificationResponseDTO(
            total_sent=len(request.recipients), total_failed=0, notification_ids=notification_ids
        )

    def _create_response(self, notification_id: UUID, provider: str) -> NotificationResponseDTO:
        return NotificationResponseDTO(
            notification_id=notification_id, status="sent", provider=provider, sent_at=datetime.now(UTC)
        )
