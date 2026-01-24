from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.payment.Payment import Payment
from app.domain.factory.object.ValueObject import PaymentStatus


@pytest.mark.unit
class TestPayment:
    def test_is_completed_returns_true_when_status_completed(self, test_payment):
        test_payment.payment_status = PaymentStatus.COMPLETED

        assert test_payment.is_completed() is True

    def test_is_pending_returns_true_when_status_pending(self, test_payment):
        test_payment.payment_status = PaymentStatus.PENDING

        assert test_payment.is_pending() is True

    def test_can_be_refunded_returns_false_when_not_completed(self, test_payment, mock_datetime):
        test_payment.payment_status = PaymentStatus.PENDING

        result = test_payment.can_be_refunded(mock_datetime, refund_window_days=30)

        assert result is False

    def test_can_be_refunded_returns_false_when_paid_at_is_none(self, test_payment, mock_datetime):
        test_payment.payment_status = PaymentStatus.COMPLETED
        test_payment.paid_at = None

        result = test_payment.can_be_refunded(mock_datetime, refund_window_days=30)

        assert result is False

    def test_can_be_refunded_returns_false_when_already_refunded(self, test_payment, mock_datetime):
        test_payment.payment_status = PaymentStatus.REFUNDED
        test_payment.paid_at = mock_datetime - timedelta(days=10)

        result = test_payment.can_be_refunded(mock_datetime, refund_window_days=30)

        assert result is False

    def test_can_be_refunded_returns_false_when_outside_window(self, test_payment, mock_datetime):
        test_payment.payment_status = PaymentStatus.COMPLETED
        test_payment.paid_at = mock_datetime - timedelta(days=31)

        result = test_payment.can_be_refunded(mock_datetime, refund_window_days=30)

        assert result is False

    def test_can_be_refunded_returns_true_when_within_window(self, test_payment, mock_datetime):
        test_payment.payment_status = PaymentStatus.COMPLETED
        test_payment.paid_at = mock_datetime - timedelta(days=10)

        result = test_payment.can_be_refunded(mock_datetime, refund_window_days=30)

        assert result is True

    def test_can_be_cancelled_returns_true_when_pending(self, test_payment):
        test_payment.payment_status = PaymentStatus.PENDING

        assert test_payment.can_be_cancelled() is True

    def test_can_be_cancelled_returns_true_when_processing(self, test_payment):
        test_payment.payment_status = PaymentStatus.PROCESSING

        assert test_payment.can_be_cancelled() is True

    def test_can_be_cancelled_returns_false_when_completed(self, test_payment):
        test_payment.payment_status = PaymentStatus.COMPLETED

        assert test_payment.can_be_cancelled() is False

    def test_mark_completed_updates_status_and_metadata(self, test_payment, mock_datetime):
        transaction_id = "txn_123456"

        test_payment.mark_completed(mock_datetime, transaction_id)

        assert test_payment.payment_status == PaymentStatus.COMPLETED
        assert test_payment.paid_at == mock_datetime
        assert test_payment.payment_gateway_transaction_id == transaction_id
        assert test_payment.updated_at == mock_datetime

    def test_mark_processing_updates_status_and_timestamp(self, test_payment, mock_datetime):
        test_payment.mark_processing(mock_datetime)

        assert test_payment.payment_status == PaymentStatus.PROCESSING
        assert test_payment.updated_at == mock_datetime

    def test_mark_failed_updates_status_with_error(self, test_payment, mock_datetime):
        error_message = "Payment gateway error"

        test_payment.mark_failed(mock_datetime, error_message)

        assert test_payment.payment_status == PaymentStatus.FAILED
        assert test_payment.failed_reason == error_message
        assert test_payment.updated_at == mock_datetime

    def test_mark_cancelled_updates_status_and_timestamp(self, test_payment, mock_datetime):
        test_payment.mark_cancelled(mock_datetime)

        assert test_payment.payment_status == PaymentStatus.CANCELLED
        assert test_payment.updated_at == mock_datetime

    def test_mark_refunded_updates_status_with_reason(self, test_payment, mock_datetime):
        reason = "Customer request"

        test_payment.mark_refunded(mock_datetime, reason)

        assert test_payment.payment_status == PaymentStatus.REFUNDED
        assert test_payment.refunded_at == mock_datetime
        assert test_payment.refund_reason == reason
        assert test_payment.updated_at == mock_datetime

    def test_get_amount_formatted_returns_currency_with_amount(self, test_payment):
        test_payment.currency = "USD"
        test_payment.amount = Decimal("123.45")

        result = test_payment.get_amount_formatted()

        assert result == "USD 123.45"
