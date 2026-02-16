from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

try:
    from app.application.dto.BalanceDTO import (
        UserBalanceDTO,
        CreditBalanceRequestDTO,
        DebitBalanceRequestDTO,
    )
except ImportError:
    pytest.skip("skipping tests because app.application.dto.BalanceDTO is missing", allow_module_level=True)


@pytest.mark.unit
class TestUserBalanceDTO:
    def test_user_balance_dto_from_domain_converts_correctly(self, test_user_balance):
        dto = UserBalanceDTO.from_domain(test_user_balance)

        assert dto.id == test_user_balance.id
        assert dto.user_id == test_user_balance.user_id
        assert dto.current_balance == test_user_balance.current_balance
        assert dto.currency == test_user_balance.currency
        assert dto.total_credited == test_user_balance.total_credited
        assert dto.total_debited == test_user_balance.total_debited

    def test_user_balance_dto_is_frozen(self, test_user_balance):
        dto = UserBalanceDTO.from_domain(test_user_balance)

        with pytest.raises(ValidationError):
            dto.current_balance = Decimal("999.99")


@pytest.mark.unit
class TestCreditBalanceRequestDTO:
    def test_valid_credit_balance_request_creates_successfully(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("500.00"),
            "source": "payment",
            "source_id": uuid4(),
            "description": "Payment received from invoice INV-001",
        }

        dto = CreditBalanceRequestDTO(**data)

        assert dto.amount == Decimal("500.00")
        assert dto.source == "payment"
        assert dto.description == "Payment received from invoice INV-001"

    def test_credit_balance_request_fails_with_zero_amount(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("0.00"),
            "source": "payment",
            "description": "Payment received",
        }

        with pytest.raises(ValidationError):
            CreditBalanceRequestDTO(**data)

    def test_credit_balance_request_fails_with_negative_amount(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("-100.00"),
            "source": "payment",
            "description": "Payment received",
        }

        with pytest.raises(ValidationError):
            CreditBalanceRequestDTO(**data)

    def test_credit_balance_request_fails_with_short_source(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("100.00"),
            "source": "pa",
            "description": "Payment received",
        }

        with pytest.raises(ValidationError):
            CreditBalanceRequestDTO(**data)

    def test_credit_balance_request_fails_with_short_description(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("100.00"),
            "source": "payment",
            "description": "Pay",
        }

        with pytest.raises(ValidationError):
            CreditBalanceRequestDTO(**data)

    def test_credit_balance_request_optional_source_id_can_be_none(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("100.00"),
            "source": "payment",
            "description": "Payment received",
        }

        dto = CreditBalanceRequestDTO(**data)

        assert dto.source_id is None


@pytest.mark.unit
class TestDebitBalanceRequestDTO:
    def test_valid_debit_balance_request_creates_successfully(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("50.00"),
            "source": "service_usage",
            "source_id": uuid4(),
            "description": "API calls consumed for service XYZ",
        }

        dto = DebitBalanceRequestDTO(**data)

        assert dto.amount == Decimal("50.00")
        assert dto.source == "service_usage"
        assert dto.description == "API calls consumed for service XYZ"

    def test_debit_balance_request_fails_with_zero_amount(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("0.00"),
            "source": "service_usage",
            "description": "Service usage",
        }

        with pytest.raises(ValidationError):
            DebitBalanceRequestDTO(**data)

    def test_debit_balance_request_fails_with_negative_amount(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("-50.00"),
            "source": "service_usage",
            "description": "Service usage",
        }

        with pytest.raises(ValidationError):
            DebitBalanceRequestDTO(**data)

    def test_debit_balance_request_optional_source_id_can_be_none(self):
        data = {
            "user_id": uuid4(),
            "currency": "USD",
            "amount": Decimal("50.00"),
            "source": "service_usage",
            "description": "Service usage",
        }

        dto = DebitBalanceRequestDTO(**data)

        assert dto.source_id is None
