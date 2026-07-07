from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID
from app.domain.authentication.Otp import OtpCode
from app.domain.factory.object.ValueObject import (
    SessionStatus,
    SessionType,
)
from app.domain.authorization.Session import Session as AuthSession

@dataclass
class SessionDomain:
    id : UUID
    created_at: datetime
    expired_at: datetime
    session_type : SessionType
    status : SessionStatus
    identifier : str | None = None
    ip_address : str | None = None
    user_id : UUID | None = None
    payload : dict | None = None
    user_agent : str | None = None
    last_activity_at : datetime | None = None
    device_fingerprint : str | None = None
    location_data : dict | None = None
    revoked_at : datetime | None = None

    @classmethod
    def from_otp_created(
        cls,
        otp_entity: OtpCode,
        identifier: str,
        ip_address: str,
    ) -> "SessionDomain":
        return cls(
            id=otp_entity.id,
            identifier=identifier,
            ip_address=ip_address,
            created_at=otp_entity.created_at,
            expired_at=otp_entity.expired_at,
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE,
            user_id=otp_entity.user_id,
            payload={
                "code_hash": otp_entity.code_hash,
                "delivery_method": otp_entity.delivery_method.value,
                "delivery_target": otp_entity.delivery_target,
                "purpose": otp_entity.purpose.value,
                "attempts": 0
            }
        )

    @classmethod
    def from_auth_created(
        cls,
        auth_session: AuthSession,
        device_fingerprint: str
    ) -> "SessionDomain":
        return cls(
            id=auth_session.id,
            identifier=device_fingerprint,
            ip_address=auth_session.ip_address,
            created_at=auth_session.created_at,
            expired_at=auth_session.expires_at,
            status=SessionStatus.ACTIVE,
            session_type=SessionType.AUTHENTICATED,
            user_id=auth_session.user_id,
            payload={
                "refresh_token_hash": auth_session.refresh_token_hash,
                "device_info": auth_session.device_info,
                "permissions": [], #TODO: to be filled with actual permissions
                "roles": []
            }
        )
    def is_expired(self) -> bool:
        current_time = datetime.now(UTC)
        return current_time > self.expired_at
