from pydantic import BaseModel, EmailStr, ConfigDict, SecretStr, Field
from pydantic import alias_generators
from pydantic_extra_types.phone_numbers import PhoneNumber
from pydantic_extra_types.country import CountryAlpha2
from uuid import UUID
from datetime import datetime

class BaseDTO(BaseModel):
    model_config = ConfigDict(
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
        from_attributes=True,
        strict=True,
        frozen=True,
    )

class ContactInfoDTO(BaseDTO):
    email: EmailStr | None = None
    phone_number: PhoneNumber | None = None
    username: str | None = None
    company: str | None = None

class UserDetailsDTO(BaseDTO):
    contact_info: ContactInfoDTO
    region: CountryAlpha2 | None = Field(..., min_length=2, max_length=5)

class UserAccountStatusDTO(BaseDTO):
    is_active: bool
    is_verified: bool
    actived_at: datetime | None = None
    verified_at:datetime | None = None

class RegisterUserRequestDTO(BaseDTO):
    username: str = Field(..., min_length=3)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=10)
    region: CountryAlpha2 | None = None
    company: str | None = None
    password: SecretStr = Field(..., min_length=8)
    otp_code: str | None = None
    provider_code: str | None = None
    device_fingerprint: str | None = None
    ip_address: str | None = None

class LoginUserRequestDTO(BaseDTO):
    username: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    password: SecretStr = Field(default=None, min_length=8)
    provider_code: str | None = None
    device_fingerprint: str | None = None
    ip_address: str | None = None
    otp_code: str | None = None
    provider_code: str | None = None

class AuthenticationResponseDTO(BaseDTO):
    user_id: UUID
    session_id : UUID
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "Bearer"
    user_account_status: UserAccountStatusDTO | None = None
    user_details: UserDetailsDTO | None = None

class RevokeUserSessionRequestDTO(BaseDTO):
    user_id: UUID
    session_id: UUID | None = None

