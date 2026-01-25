from pydantic import BaseModel, Field, IPvAnyAddress, ConfigDict
from app.domain.factory.object.ValueObject import SessionType, SessionStatus, AuthProviderType
from app.application.utils.UuidGenerator import UuidGenerator
from uuid import UUID
from datetime import datetime
from typing import Any, ClassVar

# Pindahkan import ke sini
from app.domain.session.SessionDomain import SessionDomain as SessionDomainClass

class BaseDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

class CreateOtpSessionRequestDTO(BaseDTO):
    device_fingerprint: str = Field(
        ...,
        min_length=5,
        )
    ip_address: IPvAnyAddress | None = Field(
        )
    provider_target: AuthProviderType = Field(
        ...,
        )
    provider_value: str = Field(
        ...,
        min_length=5,
        )
    purpose: SessionType = Field(
        ...,
        min_length=3,
        )
    user_id : UUID | None = None
    
class CreateUserSessionRequestDTO(CreateOtpSessionRequestDTO):
    user_id: UUID = Field(
        default_factory=UuidGenerator().generate,
        )
    device_fingerprint : str
    ip_address : IPvAnyAddress | None = None
    metadata : dict[str, Any] | None = Field(default_factory=dict)

class SessionResponseDTO(BaseDTO):
    # Hapus pernyataan import di sini
    # Dan jangan menempatkan SessionDomain sebagai atribut kelas tanpa anotasi

    session_id : UUID
    status : SessionStatus
    type : SessionType
    expires_at : datetime
    is_authenticated : bool
    
    @classmethod
    def from_domain(
        cls,
        domain: SessionDomainClass,  # Gunakan SessionDomainClass yang diimport di atas
    ) -> "SessionResponseDTO":
        return cls(
            session_id=domain.id,
            status=domain.status,
            type=domain.session_type,  # Perhatikan: di domain mungkin session_type, bukan Type
            expires_at=domain.expired_at,
            is_authenticated=domain.user_id is not None
        )