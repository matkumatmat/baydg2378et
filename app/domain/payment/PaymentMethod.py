from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class PaymentMethod:
    id: UUID
    user_id: UUID
    payment_type: str
    provider: str
    is_default: bool
    card_last_four: str | None
    card_brand: str | None
    expiry_month: int | None
    expiry_year: int | None
    billing_name: str | None
    billing_email: str | None
    billing_phone: str | None
    billing_address: dict[str, str] | None
    payment_gateway_method_id: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    def is_card(self) -> bool:
        return self.payment_type in ["credit_card", "debit_card"]

    def is_bank_transfer(self) -> bool:
        return self.payment_type == "bank_transfer"

    def is_ewallet(self) -> bool:
        return self.payment_type in ["e_wallet", "digital_wallet"]

    def is_expired(self, current_time: datetime) -> bool:
        if not self.is_card():
            return False
        if self.expiry_month is None or self.expiry_year is None:
            return True
        current_year = current_time.year
        current_month = current_time.month
        if self.expiry_year < current_year:
            return True
        if self.expiry_year == current_year and self.expiry_month < current_month:
            return True
        return False

    def can_be_used(self, current_time: datetime) -> bool:
        return self.is_active and not self.is_expired(current_time)

    def mask_card_number(self) -> str:
        if self.card_last_four:
            return f"****{self.card_last_four}"
        return "****"

    def get_display_name(self) -> str:
        if self.is_card() and self.card_brand and self.card_last_four:
            return f"{self.card_brand} ****{self.card_last_four}"
        return self.provider

    def mark_as_default(self) -> None:
        self.is_default = True

    def unmark_as_default(self) -> None:
        self.is_default = False

    def deactivate(self) -> None:
        self.is_active = False

    def activate(self) -> None:
        self.is_active = True
