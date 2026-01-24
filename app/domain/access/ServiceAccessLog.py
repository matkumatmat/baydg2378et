from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class ServiceAccessLog:
    id: UUID
    user_id: UUID
    service_id: UUID
    endpoint: str
    method: str
    status_code: int
    response_time_ms: int
    ip_address: str
    user_agent: str
    quota_used: int
    error_message: str | None
    request_id: str | None
    accessed_at: datetime

    def is_success(self) -> bool:
        return 200 <= self.status_code < 300

    def is_client_error(self) -> bool:
        return 400 <= self.status_code < 500

    def is_server_error(self) -> bool:
        return 500 <= self.status_code < 600

    def is_error(self) -> bool:
        return self.status_code >= 400

    def is_slow_request(self, threshold_ms: int = 1000) -> bool:
        return self.response_time_ms > threshold_ms

    def was_rate_limited(self) -> bool:
        return self.status_code == 429

    def was_unauthorized(self) -> bool:
        return self.status_code == 401

    def was_forbidden(self) -> bool:
        return self.status_code == 403

    def get_response_time_seconds(self) -> float:
        return self.response_time_ms / 1000.0
