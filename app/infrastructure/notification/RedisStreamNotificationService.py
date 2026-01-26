import json
from uuid import UUID
from datetime import datetime, UTC
import structlog
from redis.asyncio import Redis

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

class RedisStreamNotificationService(INotificationService):
    def __init__(self, redis_client: Redis, stream_key: str = "events:notifications"):
        self._redis = redis_client
        self._stream_key = stream_key
        self._uuid_generator = UuidGenerator()

    async def _publish(self, event_type: str, payload: dict) -> UUID:
        notification_id = self._uuid_generator.generate()
        event = {
            "id": str(notification_id),
            "type": event_type,
            "payload": json.dumps(payload), # Serialize payload to string
            "created_at": datetime.now(UTC).isoformat()
        }
        await self._redis.xadd(self._stream_key, event)
        logger.info(f"Published notification event: {event_type}", notification_id=str(notification_id))
        return notification_id

    async def send_email(self, request: SendEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_email", request.model_dump())
        return self._create_response(notification_id, "email")

    async def send_sms(self, request: SendSmsRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_sms", request.model_dump())
        return self._create_response(notification_id, "sms")

    async def send_whatsapp(self, request: SendWhatsAppRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_whatsapp", request.model_dump())
        return self._create_response(notification_id, "whatsapp")

    async def send_otp_email(self, request: SendOtpEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_otp_email", request.model_dump())
        return self._create_response(notification_id, "email")

    async def send_otp_sms(self, request: SendOtpSmsRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_otp_sms", request.model_dump())
        return self._create_response(notification_id, "sms")

    async def send_otp_whatsapp(self, request: SendOtpWhatsAppRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_otp_whatsapp", request.model_dump())
        return self._create_response(notification_id, "whatsapp")

    async def send_marketing_email(self, request: SendMarketingEmailRequestDTO) -> NotificationResponseDTO:
        notification_id = await self._publish("send_marketing_email", request.model_dump())
        return self._create_response(notification_id, "email")

    async def send_bulk_email(self, request: SendBulkEmailRequestDTO) -> BulkNotificationResponseDTO:
        # For bulk, we might want to publish individual events or one big batch.
        # Publishing individual events is usually safer for consumers.
        notification_ids = []
        for recipient in request.recipients:
            # Create sub-request for each recipient
            single_payload = {
                "recipient": recipient,
                "subject": request.subject,
                "body_html": request.body_html,
                "body_text": request.body_text
            }
            notification_id = await self._publish("send_email", single_payload)
            notification_ids.append(notification_id)

        return BulkNotificationResponseDTO(
            total_sent=len(request.recipients), # Sent to queue
            total_failed=0,
            notification_ids=notification_ids
        )

    def _create_response(self, notification_id: UUID, provider: str) -> NotificationResponseDTO:
        return NotificationResponseDTO(
            notification_id=notification_id,
            status="queued",
            provider=provider,
            sent_at=datetime.now(UTC)
        )
