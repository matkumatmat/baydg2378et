from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID


@dataclass
class ServiceRegistry:
    id: UUID
    service_id: UUID
    service_url: str
    service_version: str
    health_check_url: str
    is_healthy: bool
    last_health_check_at: datetime | None
    health_check_interval_minutes: int
    registered_by: UUID
    registered_at: datetime
    updated_at: datetime

    def is_available(self) -> bool:
        return self.is_healthy

    def needs_health_check(self, current_time: datetime) -> bool:
        if self.last_health_check_at is None:
            return True
        time_since_check = current_time - self.last_health_check_at
        check_interval = timedelta(minutes=self.health_check_interval_minutes)
        return time_since_check >= check_interval

    def mark_healthy(self, check_time: datetime) -> None:
        self.is_healthy = True
        self.last_health_check_at = check_time
        self.updated_at = check_time

    def mark_unhealthy(self, check_time: datetime) -> None:
        self.is_healthy = False
        self.last_health_check_at = check_time
        self.updated_at = check_time

    def get_health_status(self) -> str:
        return "healthy" if self.is_healthy else "unhealthy"

    def update_service_url(self, new_url: str, updated_at: datetime) -> None:
        self.service_url = new_url
        self.updated_at = updated_at

    def update_health_check_url(self, new_url: str, updated_at: datetime) -> None:
        self.health_check_url = new_url
        self.updated_at = updated_at
