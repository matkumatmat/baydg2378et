from dataclasses import dataclass
from uuid import UUID
from datetime import UTC, datetime, timedelta

from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose


@dataclass
class OtpCode:
    id: UUID
    user_id: UUID | None
    original_code: str
    code_hash: str
    delivery_target: str
    delivery_method: OtpDeliveryMethod
    purpose: OtpPurpose
    expired_at: datetime
    created_at: datetime
    updated_at: datetime
    is_used: bool
    used_at: datetime | None
    identifier: str | None = None

    def is_expired(self, current_time: datetime) -> bool:
        return current_time > self.expired_at

    def mark_used(self, current_time: datetime) -> None:
        self.is_used = True
        self.used_at = current_time

    def is_valid(self, code_hash: str, current_time: datetime) -> bool:
        return not self.is_expired(current_time) and self.code_hash == code_hash and not self.is_used

    def match_target(self, target: str) -> bool:
        return self.delivery_target == target

    def for_registration(self) -> bool:
        return self.purpose == OtpPurpose.REGISTRATION

    def for_login(self) -> bool:
        return self.purpose == OtpPurpose.LOGIN

    def for_password_reset(self) -> bool:
        return self.purpose == OtpPurpose.PASSWORD_RESET


@dataclass
class OtpPolicy:
    expiry_seconds: int
    code_length: int
    max_retries: int = 5

    @staticmethod
    def default() -> "OtpPolicy":
        return OtpPolicy(expiry_seconds=300, code_length=6)

    @staticmethod
    def from_config(expiry_seconds: int, code_length: int) -> "OtpPolicy":
        return OtpPolicy(expiry_seconds=expiry_seconds, code_length=code_length)

    def get_expiry_timedelta(self) -> timedelta:
        return timedelta(seconds=self.expiry_seconds)

    def get_current_time(self) -> datetime:
        return datetime.now(UTC)

    def get_code_length(self) -> int:
        return self.code_length

    def get_expiry_seconds(self) -> int:
        return self.expiry_seconds

    def get_max_retries(self) -> int:
        return self.max_retries
