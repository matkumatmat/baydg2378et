from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass
class UserBalance:
    id: UUID
    user_id: UUID
    current_balance: Decimal
    currency: str
    total_credited: Decimal
    total_debited: Decimal
    last_transaction_at: datetime | None
    created_at: datetime
    updated_at: datetime

    def has_sufficient_balance(self, amount: Decimal) -> bool:
        return self.current_balance >= amount

    def credit(self, amount: Decimal, transaction_time: datetime) -> None:
        if amount <= 0:
            raise ValueError("Credit amount must be positive")
        self.current_balance += amount
        self.total_credited += amount
        self.last_transaction_at = transaction_time
        self.updated_at = transaction_time

    def debit(self, amount: Decimal, transaction_time: datetime) -> None:
        if amount <= 0:
            raise ValueError("Debit amount must be positive")
        if not self.has_sufficient_balance(amount):
            raise ValueError("Insufficient balance")
        self.current_balance -= amount
        self.total_debited += amount
        self.last_transaction_at = transaction_time
        self.updated_at = transaction_time

    def is_negative(self) -> bool:
        return self.current_balance < 0

    def is_zero(self) -> bool:
        return self.current_balance == 0

    def get_available_balance(self) -> Decimal:
        return self.current_balance

    def get_balance_formatted(self) -> str:
        return f"{self.currency} {self.current_balance:.2f}"
