from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator, SecretStr

class ForgetPasswordRequestDTO(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    device_fingerprint: str | None = None
    ip_address: str | None = None

    @field_validator("phone")
    @classmethod
    def validate_contact(cls, v, values):
        if not v and not values.data.get("email"):
            raise ValueError("Either email or phone must be provided")
        return v

class VerifyForgetPasswordOtpDTO(BaseModel):
    session_id: UUID
    otp_code: str
    device_fingerprint: str | None = None

class ResetPasswordRequestDTO(BaseModel):
    session_id: UUID
    new_password: SecretStr
    confirm_password: SecretStr
    device_fingerprint: str | None = None
    ip_address: str | None = None

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if "new_password" in info.data and v.get_secret_value() != info.data["new_password"].get_secret_value():
            raise ValueError("Passwords do not match")
        return v
