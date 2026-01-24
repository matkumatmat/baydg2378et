from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domain.factory.object.ValueObject import InvoiceStatus


@dataclass
class InvoiceItem:
    description: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal

    def calculate_total(self) -> Decimal:
        return Decimal(self.quantity) * self.unit_price


@dataclass
class Invoice:
    id: UUID
    user_id: UUID
    payment_id: UUID | None
    invoice_number: str
    amount: Decimal
    currency: str
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    billing_period_start: datetime | None
    billing_period_end: datetime | None
    issued_at: datetime
    due_at: datetime
    paid_at: datetime | None
    status: InvoiceStatus
    invoice_items: list[InvoiceItem]
    notes: str | None
    created_at: datetime
    updated_at: datetime

    def is_draft(self) -> bool:
        return self.status == InvoiceStatus.DRAFT

    def is_issued(self) -> bool:
        return self.status == InvoiceStatus.ISSUED

    def is_paid(self) -> bool:
        return self.status == InvoiceStatus.PAID

    def is_overdue(self, current_time: datetime) -> bool:
        if self.is_paid() or self.is_cancelled():
            return False
        return current_time > self.due_at

    def is_cancelled(self) -> bool:
        return self.status == InvoiceStatus.CANCELLED

    def calculate_subtotal(self) -> Decimal:
        return sum(item.total_price for item in self.invoice_items)

    def calculate_total(self) -> Decimal:
        subtotal = self.calculate_subtotal()
        return subtotal + self.tax_amount - self.discount_amount

    def mark_issued(self, issued_at: datetime) -> None:
        self.status = InvoiceStatus.ISSUED
        self.issued_at = issued_at
        self.updated_at = issued_at

    def mark_paid(self, paid_at: datetime, payment_id: UUID) -> None:
        self.status = InvoiceStatus.PAID
        self.paid_at = paid_at
        self.payment_id = payment_id
        self.updated_at = paid_at

    def mark_cancelled(self, cancelled_at: datetime) -> None:
        self.status = InvoiceStatus.CANCELLED
        self.updated_at = cancelled_at

    def mark_overdue(self, current_time: datetime) -> None:
        if self.is_overdue(current_time):
            self.status = InvoiceStatus.OVERDUE
            self.updated_at = current_time

    def add_item(self, item: InvoiceItem) -> None:
        self.invoice_items.append(item)
        self.amount = self.calculate_subtotal()
        self.total_amount = self.calculate_total()

    def can_be_paid(self) -> bool:
        return self.is_issued() or self.is_overdue(datetime.now())
