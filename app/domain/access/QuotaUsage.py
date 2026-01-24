from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from app.domain.factory.object.ValueObject import QuotaResetPeriod


@dataclass
class QuotaUsage:
    id: UUID
    user_id: UUID
    service_id: UUID
    plan_id: UUID
    quota_type: str
    current_usage: int
    quota_limit: int
    reset_at: datetime
    period: QuotaResetPeriod
    created_at: datetime
    updated_at: datetime

    def has_quota_available(self) -> bool:
        return self.current_usage < self.quota_limit

    def get_remaining_quota(self) -> int:
        remaining = self.quota_limit - self.current_usage
        return max(0, remaining)

    def increment_usage(self, amount: int = 1) -> None:
        self.current_usage += amount
        self.updated_at = datetime.now()

    def is_over_quota(self) -> bool:
        return self.current_usage >= self.quota_limit

    def should_reset(self, current_time: datetime) -> bool:
        return current_time >= self.reset_at

    def reset_usage(self, reset_time: datetime) -> None:
        self.current_usage = 0
        self.reset_at = self._calculate_next_reset(reset_time)
        self.updated_at = reset_time

    def _calculate_next_reset(self, from_time: datetime) -> datetime:
        if self.period == QuotaResetPeriod.DAILY:
            return from_time + timedelta(days=1)
        elif self.period == QuotaResetPeriod.MONTHLY:
            if from_time.month == 12:
                return from_time.replace(year=from_time.year + 1, month=1, day=1)
            else:
                return from_time.replace(month=from_time.month + 1, day=1)
        elif self.period == QuotaResetPeriod.YEARLY:
            return from_time.replace(year=from_time.year + 1, month=1, day=1)
        else:
            return from_time + timedelta(days=365 * 100)

    def get_usage_percentage(self) -> float:
        if self.quota_limit == 0:
            return 100.0
        return (self.current_usage / self.quota_limit) * 100
