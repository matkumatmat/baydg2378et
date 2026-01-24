from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.domain.factory.object.ValueObject import PaymentStatus


@dataclass
class Payment:
    id: UUID
    user_id: UUID
    user_plan_id: UUID
    amount: Decimal
    currency: str
    payment_status: PaymentStatus
    payment_method_id: UUID
    payment_gateway: str
    payment_gateway_transaction_id: str | None
    payment_gateway_metadata: dict[str, Any]
    paid_at: datetime | None
    failed_reason: str | None
    refunded_at: datetime | None
    refund_reason: str | None
    created_at: datetime
    updated_at: datetime

    def is_completed(self) -> bool:
        return self.payment_status == PaymentStatus.COMPLETED

    def is_pending(self) -> bool:
        return self.payment_status == PaymentStatus.PENDING

    def is_processing(self) -> bool:
        return self.payment_status == PaymentStatus.PROCESSING

    def is_failed(self) -> bool:
        return self.payment_status == PaymentStatus.FAILED

    def is_cancelled(self) -> bool:
        return self.payment_status == PaymentStatus.CANCELLED

    def is_refunded(self) -> bool:
        return self.payment_status == PaymentStatus.REFUNDED

    def can_be_refunded(self, current_time: datetime, refund_window_days: int = 30) -> bool:
        if not self.is_completed():
            return False
        if self.paid_at is None:
            return False
        if self.is_refunded():
            return False
        time_since_payment = current_time - self.paid_at
        return time_since_payment <= timedelta(days=refund_window_days)

    def can_be_cancelled(self) -> bool:
        return self.is_pending() or self.is_processing()

    def mark_completed(self, paid_at: datetime, transaction_id: str) -> None:
        self.payment_status = PaymentStatus.COMPLETED
        self.paid_at = paid_at
        self.payment_gateway_transaction_id = transaction_id
        self.updated_at = paid_at

    def mark_processing(self, updated_at: datetime) -> None:
        self.payment_status = PaymentStatus.PROCESSING
        self.updated_at = updated_at

    def mark_failed(self, failed_at: datetime, error_message: str) -> None:
        self.payment_status = PaymentStatus.FAILED
        self.failed_reason = error_message
        self.updated_at = failed_at

    def mark_cancelled(self, cancelled_at: datetime) -> None:
        self.payment_status = PaymentStatus.CANCELLED
        self.updated_at = cancelled_at

    def mark_refunded(self, refunded_at: datetime, reason: str) -> None:
        self.payment_status = PaymentStatus.REFUNDED
        self.refunded_at = refunded_at
        self.refund_reason = reason
        self.updated_at = refunded_at

    def get_amount_formatted(self) -> str:
        return f"{self.currency} {self.amount:.2f}"
