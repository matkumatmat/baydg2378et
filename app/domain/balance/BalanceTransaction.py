from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.domain.factory.object.ValueObject import BalanceTransactionType


@dataclass
class BalanceTransaction:
    id: UUID
    user_id: UUID
    balance_id: UUID
    transaction_type: BalanceTransactionType
    amount: Decimal
    currency: str
    balance_before: Decimal
    balance_after: Decimal
    source: str
    source_id: UUID | None
    description: str
    metadata: dict[str, Any]
    created_at: datetime

    def is_credit(self) -> bool:
        return self.transaction_type == BalanceTransactionType.CREDIT

    def is_debit(self) -> bool:
        return self.transaction_type == BalanceTransactionType.DEBIT

    def get_balance_change(self) -> Decimal:
        return self.balance_after - self.balance_before

    def is_from_payment(self) -> bool:
        return self.source == "payment"

    def is_from_refund(self) -> bool:
        return self.source == "refund"

    def is_from_service_usage(self) -> bool:
        return self.source == "service_usage"

    def is_admin_adjustment(self) -> bool:
        return self.source == "admin_adjustment"

    def get_formatted_amount(self) -> str:
        sign = "+" if self.is_credit() else "-"
        return f"{sign}{self.currency} {self.amount:.2f}"
