from dataclasses import dataclass
from uuid import UUID
from datetime import datetime

@dataclass
class User:
    id: UUID
    username: str
    email: str
    phone : str
    region : str
    company : str
    password: str
    is_active: bool
    actived_at: datetime | None
    inactived_at: datetime | None
    is_verified: bool
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime
    deleted: bool
    deleted_at: datetime | None = None

    def is_deleted(self) -> bool:
        return self.deleted

    def has_password(self) -> bool:
        return self.password is not None

    def has_username(self)-> bool:
        return self.username is not None

    def has_email(self) -> bool:
        return self.email is not None

    def has_phone(self) -> bool :
        return self.phone is not None

    def has_region(self) -> bool :
        return self.region is not None

    def has_company(self) -> bool :
        return self.company is not None

    def mark_deleted(self, deletion_time: datetime) -> None:
        self.deleted = True
        self.deleted_at = deletion_time

    def mark_verified(self, verified_time: datetime) -> None:
        self.is_verified = True
        self.verified_at = verified_time

    def mark_unverified(self) -> None:
        self.is_verified = False
        self.verified_at = None

    def mark_active(self, active_time: datetime) -> None:
        self.is_active = True
        self.actived_at = active_time

    def mark_inactive(self, inactive_time: datetime) -> None:
        self.is_active = False
        self.inactived_at = inactive_time

    def update_password(self, new_password: str) -> None:
        self.password = new_password

    def can_authenticate(self) -> bool:
        return self.is_active and self.is_verified and not self.is_deleted()

    def has_primary_contact(self) -> bool:
        return self.has_email() or self.has_phone()

    def can_add_auth_provider(self) -> bool:
        return self.has_username() or self.has_email() or self.has_phone()

    def get_primary_contact(self) -> str | None:
        if self.has_email():
            return self.email
        if self.has_phone():
            return self.phone
        return None

    def supports_password_auth(self) -> bool:
        return (self.has_email() or self.has_phone()) and self.has_password()