from pydantic import BaseModel, Field, EmailStr
from uuid import UUID
from datetime import datetime

class LoginRequestDTO(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    password: str | None = None
    device_fingerprint: str | None = None
    ip_address: str | None = None

class LoginResponseDTO(BaseModel):
    session_id: UUID
    message: str
    next_step: str # "verify_otp" or "authenticated"
    access_token: str | None = None
    refresh_token: str | None = None
    expires_at: datetime | None = None

class ValidateLoginOtpDTO(BaseModel):
    session_id: UUID
    otp_code: str
    device_fingerprint: str | None = None
    ip_address: str | None = None
