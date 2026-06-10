from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

# from app.application.dto.BaseDTO import BaseDTO
from pydantic import alias_generators
from pydantic import ConfigDict


class BaseDTO(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
        from_attributes=True,
        strict=True,
        frozen=True,
    )


class OtpDTO(BaseDTO):
    otp_code: str = Field(..., min_length=4, max_length=8)
    session_id: UUID
    provider_type: str = Field(..., min_length=4, max_length=20)
    provider_value: str = Field(..., min_length=3, max_length=255)
    created_at: datetime
    expires_at: datetime
    is_used: bool = False
    used_at: datetime | None = None
    retry_count: int = Field(default=0, ge=0)


class SendOtpRequestDTO(BaseDTO):
    provider_type: str = Field(..., min_length=4, max_length=20)
    provider_value: str = Field(..., min_length=3, max_length=255)
    purpose: str = Field(..., min_length=3, max_length=50)
    device_fingerprint: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    user_id: UUID | None = None
    session_id: UUID | None = None


class ResendOtpRequestDTO(BaseDTO):
    session_id: UUID
    device_fingerprint: str | None = None
    ip_address: str | None = None


class ValidateOtpRequestDTO(BaseDTO):
    session_id: UUID
    otp_code: str = Field(..., min_length=4, max_length=8)
    device_fingerprint: str | None = None


class OtpResponseDTO(BaseDTO):
    session_id: UUID
    provider_type: str
    expires_at: datetime
    retry_count: int
    max_retry_allowed: int = 5


class OtpValidationResultDTO(BaseDTO):
    is_valid: bool
    session_id: UUID
    user_data: dict[str, str | None] | None = None
    error_message: str | None = None
