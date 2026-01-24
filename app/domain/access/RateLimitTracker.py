from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID


@dataclass
class RateLimitTracker:
    id: UUID
    user_id: UUID
    service_id: UUID
    endpoint: str
    window_start: datetime
    window_duration_seconds: int
    max_requests: int
    current_requests: int
    created_at: datetime
    updated_at: datetime

    def can_proceed(self, current_time: datetime) -> bool:
        if self._is_window_expired(current_time):
            return True
        return self.current_requests < self.max_requests

    def increment_request(self, current_time: datetime) -> None:
        if self._is_window_expired(current_time):
            self._reset_window(current_time)
        self.current_requests += 1
        self.updated_at = current_time

    def is_rate_limited(self, current_time: datetime) -> bool:
        if self._is_window_expired(current_time):
            return False
        return self.current_requests >= self.max_requests

    def get_retry_after_seconds(self, current_time: datetime) -> int:
        if not self.is_rate_limited(current_time):
            return 0
        window_end = self.window_start + timedelta(seconds=self.window_duration_seconds)
        time_until_reset = window_end - current_time
        return max(0, int(time_until_reset.total_seconds()))

    def reset_if_needed(self, current_time: datetime) -> None:
        if self._is_window_expired(current_time):
            self._reset_window(current_time)

    def _is_window_expired(self, current_time: datetime) -> bool:
        window_end = self.window_start + timedelta(seconds=self.window_duration_seconds)
        return current_time >= window_end

    def _reset_window(self, reset_time: datetime) -> None:
        self.window_start = reset_time
        self.current_requests = 0
        self.updated_at = reset_time

    def get_remaining_requests(self) -> int:
        remaining = self.max_requests - self.current_requests
        return max(0, remaining)
