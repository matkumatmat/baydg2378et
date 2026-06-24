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
    role: str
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

    def update_profile_info(
        self,
        username: str | None = None,
        company: str | None = None,
        region: str | None = None,
        updated_time: datetime | None = None
    ) -> None:
        if username is not None:
            self.username = username
        if company is not None:
            self.company = company
        if region is not None:
            self.region = region
        if updated_time:
            self.updated_at = updated_time

    def confirm_email_update(self, new_email: str, verified_time: datetime) -> None:
        self.email = new_email
        self.updated_at = verified_time
        self.mark_verified(verified_time)

    def confirm_phone_update(self, new_phone: str, verified_time: datetime) -> None:
        self.phone = new_phone
        self.updated_at = verified_time
        self.mark_verified(verified_time)

    def change_password(self, new_hashed_password: str, updated_time: datetime) -> None:
        self.password = new_hashed_password
        self.updated_at = updated_time

    def prepare_for_soft_delete(self, deletion_time: datetime) -> None:
        self.mark_deleted(deletion_time)
        self.mark_inactive(deletion_time)
