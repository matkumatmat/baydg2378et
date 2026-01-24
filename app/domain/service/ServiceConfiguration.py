from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
import json


@dataclass
class ServiceConfiguration:
    id: UUID
    service_id: UUID
    config_key: str
    config_value: str
    config_type: str
    is_secret: bool
    description: str
    updated_by: UUID
    created_at: datetime
    updated_at: datetime

    def get_typed_value(self) -> int | float | bool | str | dict | list:
        if self.config_type == "string":
            return self.config_value
        elif self.config_type == "number":
            if "." in self.config_value:
                return float(self.config_value)
            return int(self.config_value)
        elif self.config_type == "boolean":
            return self.config_value.lower() in ("true", "1", "yes")
        elif self.config_type == "json":
            return json.loads(self.config_value)
        return self.config_value

    def is_sensitive(self) -> bool:
        return self.is_secret

    def can_be_updated_by(self, admin_id: UUID) -> bool:
        return True

    def update_value(self, new_value: str, updated_by: UUID, updated_at: datetime) -> None:
        self.config_value = new_value
        self.updated_by = updated_by
        self.updated_at = updated_at
