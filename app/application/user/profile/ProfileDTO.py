from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from uuid import UUID
from datetime import datetime


class BaseDTO(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True)


class UserProfileResponseDTO(BaseDTO):
    user_id: UUID
    username: str | None
    email: str | None
    phone: str | None
    company: str | None
    region: str | None
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class UpdateProfileInfoRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    username: str | None = Field(None, min_length=3, max_length=50)
    company: str | None = Field(None, max_length=100)
    region: str | None = Field(None, max_length=50)


class UpdateEmailRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    new_email: EmailStr
    device_fingerprint: str | None = None
    ip_address: str | None = None


class VerifyEmailUpdateRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    session_id: UUID
    otp_code: str = Field(..., min_length=4, max_length=10)
    device_fingerprint: str | None = None


class UpdatePhoneRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    new_phone: str = Field(..., min_length=10, max_length=20)
    device_fingerprint: str | None = None
    ip_address: str | None = None


class VerifyPhoneUpdateRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    session_id: UUID
    otp_code: str = Field(..., min_length=4, max_length=10)
    device_fingerprint: str | None = None


class ChangePasswordRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    old_password: SecretStr
    new_password: SecretStr = Field(..., min_length=8)


class DeleteAccountRequestDTO(BaseModel):
    model_config = ConfigDict(frozen=False, strict=True)

    confirm_password: SecretStr
    reason: str | None = Field(None, max_length=500)


class ProfileOperationResponseDTO(BaseDTO):
    success: bool
    message: str
    session_id: UUID | None = None
    expires_at: datetime | None = None
