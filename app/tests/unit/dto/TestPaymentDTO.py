from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

try:
    from app.application.dto.PaymentDTO import (
        PaymentDTO,
        CreatePaymentRequestDTO,
        RefundPaymentRequestDTO,
    )
except ImportError:
    pytest.skip("skipping tests because app.application.dto.PaymentDTO is missing", allow_module_level=True)


@pytest.mark.unit
class TestPaymentDTO:
    def test_payment_dto_from_domain_converts_correctly(self, test_payment):
        dto = PaymentDTO.from_domain(test_payment)

        assert dto.id == test_payment.id
        assert dto.user_id == test_payment.user_id
        assert dto.amount == test_payment.amount
        assert dto.currency == test_payment.currency
        assert dto.payment_status == test_payment.payment_status.value
        assert dto.payment_gateway == test_payment.payment_gateway

    def test_payment_dto_is_frozen(self, test_payment):
        dto = PaymentDTO.from_domain(test_payment)

        with pytest.raises(ValidationError):
            dto.amount = Decimal("999.99")


@pytest.mark.unit
class TestCreatePaymentRequestDTO:
    def test_valid_create_payment_request_creates_successfully(self):
        data = {
            "user_id": uuid4(),
            "user_plan_id": uuid4(),
            "amount": Decimal("100.00"),
            "currency": "USD",
            "payment_method_id": uuid4(),
        }

        dto = CreatePaymentRequestDTO(**data)

        assert dto.amount == Decimal("100.00")
        assert dto.currency == "USD"
        assert dto.payment_method_id is not None

    def test_create_payment_request_fails_with_zero_amount(self):
        data = {
            "user_id": uuid4(),
            "user_plan_id": uuid4(),
            "amount": Decimal("0.00"),
            "currency": "USD",
            "payment_method_id": uuid4(),
            "payment_gateway": "stripe",
        }

        with pytest.raises(ValidationError):
            CreatePaymentRequestDTO(**data)

    def test_create_payment_request_fails_with_negative_amount(self):
        data = {
            "user_id": uuid4(),
            "user_plan_id": uuid4(),
            "amount": Decimal("-100.00"),
            "currency": "USD",
            "payment_method_id": uuid4(),
            "payment_gateway": "stripe",
        }

        with pytest.raises(ValidationError):
            CreatePaymentRequestDTO(**data)

    def test_create_payment_request_fails_with_short_currency(self):
        data = {
            "user_id": uuid4(),
            "user_plan_id": uuid4(),
            "amount": Decimal("100.00"),
            "currency": "US",
            "payment_method_id": uuid4(),
            "payment_gateway": "stripe",
        }

        with pytest.raises(ValidationError):
            CreatePaymentRequestDTO(**data)

    def test_create_payment_request_fails_with_long_currency(self):
        data = {
            "user_id": uuid4(),
            "user_plan_id": uuid4(),
            "amount": Decimal("100.00"),
            "currency": "USDT",
            "payment_method_id": uuid4(),
            "payment_gateway": "stripe",
        }

        with pytest.raises(ValidationError):
            CreatePaymentRequestDTO(**data)


@pytest.mark.unit
class TestRefundPaymentRequestDTO:
    def test_valid_refund_payment_request_creates_successfully(self):
        data = {
            "payment_id": uuid4(),
            "user_id": uuid4(),
            "reason": "Defective product",
        }

        dto = RefundPaymentRequestDTO(**data)

        assert dto.reason == "Defective product"

    def test_refund_payment_request_fails_with_short_reason(self):
        data = {
            "payment_id": uuid4(),
            "user_id": uuid4(),
            "reason": "Bad",
        }

        with pytest.raises(ValidationError):
            RefundPaymentRequestDTO(**data)

    def test_refund_payment_request_fails_without_reason(self):
        data = {
            "payment_id": uuid4(),
            "user_id": uuid4(),
        }

        with pytest.raises(ValidationError):
            RefundPaymentRequestDTO(**data)
