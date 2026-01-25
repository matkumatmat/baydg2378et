from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, EmailStr
from pydantic import alias_generators


class BaseDTO(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
        from_attributes=True,
        strict=True,
        frozen=True,
    )


class SendEmailRequestDTO(BaseDTO):
    recipient: EmailStr
    subject: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    template_id: str | None = None
    template_data: dict[str, str | int | float | bool] | None = None
    sender_name: str | None = None
    reply_to: EmailStr | None = None
    cc: list[EmailStr] | None = None
    bcc: list[EmailStr] | None = None


class SendSmsRequestDTO(BaseDTO):
    recipient: str = Field(..., min_length=8, max_length=20)
    message: str = Field(..., min_length=1, max_length=1600)
    sender_id: str | None = None
    priority: str = Field(default="normal", pattern="^(low|normal|high)$")


class SendWhatsAppRequestDTO(BaseDTO):
    recipient: str = Field(..., min_length=8, max_length=20)
    message: str = Field(..., min_length=1, max_length=4096)
    template_id: str | None = None
    template_params: list[str] | None = None
    media_url: str | None = None


class SendOtpEmailRequestDTO(BaseDTO):
    recipient: EmailStr
    otp_code: str = Field(..., min_length=4, max_length=8)
    purpose: str = Field(..., min_length=3, max_length=50)
    expires_in_minutes: int = Field(default=10, ge=1, le=60)
    user_name: str | None = None
    validation_url: str | None = None


class SendOtpSmsRequestDTO(BaseDTO):
    recipient: str = Field(..., min_length=8, max_length=20)
    otp_code: str = Field(..., min_length=4, max_length=8)
    purpose: str = Field(..., min_length=3, max_length=50)
    expires_in_minutes: int = Field(default=10, ge=1, le=60)
    validation_url: str | None = None


class SendOtpWhatsAppRequestDTO(BaseDTO):
    recipient: str = Field(..., min_length=8, max_length=20)
    otp_code: str = Field(..., min_length=4, max_length=8)
    purpose: str = Field(..., min_length=3, max_length=50)
    expires_in_minutes: int = Field(default=10, ge=1, le=60)
    validation_url: str | None = None


class SendMarketingEmailRequestDTO(BaseDTO):
    recipient: EmailStr
    campaign_id: str = Field(..., min_length=1, max_length=100)
    template_id: str = Field(..., min_length=1, max_length=100)
    personalization_data: dict[str, str | int | float | bool]
    unsubscribe_token: str | None = None


class SendBulkEmailRequestDTO(BaseDTO):
    recipients: list[EmailStr] = Field(..., min_length=1, max_length=1000)
    subject: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    template_id: str | None = None
    template_data: dict[str, str | int | float | bool] | None = None


class NotificationResponseDTO(BaseDTO):
    notification_id: UUID
    status: str = Field(..., pattern="^(sent|failed|pending|queued)$")
    provider: str
    sent_at: datetime | None = None
    error_message: str | None = None


class BulkNotificationResponseDTO(BaseDTO):
    total_sent: int = Field(ge=0)
    total_failed: int = Field(ge=0)
    notification_ids: list[UUID]
    failed_recipients: list[str] | None = None
