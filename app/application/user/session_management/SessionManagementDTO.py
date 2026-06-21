from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime


class BaseDTO(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True)


class SessionDetailDTO(BaseDTO):
    session_id: UUID
    device_info: str
    device_fingerprint: str | None
    user_agent: str | None
    ip_address: str | None
    location: str | None
    created_at: datetime
    last_activity_at: datetime | None
    expires_at: datetime
    status: str
    is_current: bool = False

    @classmethod
    def from_domain(cls, session, current_session_id: UUID | None = None):
        return cls(
            session_id=session.id,
            device_info=cls._parse_device_info(session.user_agent),
            device_fingerprint=session.device_fingerprint,
            user_agent=session.user_agent,
            ip_address=session.ip_address,
            location=cls._format_location(session.location_data),
            created_at=session.created_at,
            last_activity_at=session.last_activity_at,
            expires_at=session.expired_at,
            status=session.status.value if hasattr(session.status, "value") else str(session.status),
            is_current=(session.id == current_session_id) if current_session_id else False,
        )

    @staticmethod
    def _parse_device_info(user_agent: str | None) -> str:
        if not user_agent:
            return "Unknown Device"
        if "Chrome" in user_agent:
            return "Chrome Browser"
        if "Firefox" in user_agent:
            return "Firefox Browser"
        if "Safari" in user_agent:
            return "Safari Browser"
        if "Mobile" in user_agent or "Android" in user_agent:
            return "Mobile Device"
        return "Unknown Device"

    @staticmethod
    def _format_location(location_data: dict | None) -> str | None:
        if not location_data:
            return None
        city = location_data.get("city", "Unknown")
        country = location_data.get("country", "Unknown")
        return f"{city}, {country}"


class SessionHistoryDTO(BaseDTO):
    session_id: UUID
    device_info: str
    ip_address: str | None
    created_at: datetime
    ended_at: datetime | None
    status: str

    @classmethod
    def from_domain(cls, session):
        ended_at = (
            session.revoked_at
            if session.revoked_at
            else (session.expired_at if session.status.value == "expired" else None)
        )
        return cls(
            session_id=session.id,
            device_info=SessionDetailDTO._parse_device_info(session.user_agent),
            ip_address=session.ip_address,
            created_at=session.created_at,
            ended_at=ended_at,
            status=session.status.value if hasattr(session.status, "value") else str(session.status),
        )


class SessionAnalyticsDTO(BaseDTO):
    total_sessions: int
    active_sessions: int
    device_breakdown: dict[str, int]
    login_pattern: dict[str, int]
    top_locations: list[dict[str, str | int]]

    @classmethod
    def from_raw(cls, stats: dict):
        return cls(
            total_sessions=stats.get("total_sessions", 0),
            active_sessions=stats.get("active_sessions", 0),
            device_breakdown=stats.get("device_breakdown", {}),
            login_pattern=stats.get("login_pattern", {}),
            top_locations=stats.get("top_locations", []),
        )


class RevokeAllExceptCurrentResponseDTO(BaseDTO):
    revoked_count: int
    message: str
