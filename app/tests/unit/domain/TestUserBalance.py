from decimal import Decimal

import pytest

from app.domain.balance.UserBalance import UserBalance


@pytest.mark.unit
class TestUserBalance:
    def test_has_sufficient_balance_returns_true_when_balance_enough(self, test_user_balance):
        test_user_balance.current_balance = Decimal("1000.00")

        result = test_user_balance.has_sufficient_balance(Decimal("500.00"))

        assert result is True

    def test_has_sufficient_balance_returns_true_when_balance_exact(self, test_user_balance):
        test_user_balance.current_balance = Decimal("1000.00")

        result = test_user_balance.has_sufficient_balance(Decimal("1000.00"))

        assert result is True

    def test_has_sufficient_balance_returns_false_when_insufficient(self, test_user_balance):
        test_user_balance.current_balance = Decimal("1000.00")

        result = test_user_balance.has_sufficient_balance(Decimal("1500.00"))

        assert result is False

    def test_credit_increases_balance_and_totals(self, test_user_balance, mock_datetime):
        initial_balance = test_user_balance.current_balance
        initial_credited = test_user_balance.total_credited

        test_user_balance.credit(Decimal("500.00"), mock_datetime)

        assert test_user_balance.current_balance == initial_balance + Decimal("500.00")
        assert test_user_balance.total_credited == initial_credited + Decimal("500.00")
        assert test_user_balance.last_transaction_at == mock_datetime
        assert test_user_balance.updated_at == mock_datetime

    def test_credit_raises_error_when_amount_zero(self, test_user_balance, mock_datetime):
        with pytest.raises(ValueError, match="Credit amount must be positive"):
            test_user_balance.credit(Decimal("0.00"), mock_datetime)

    def test_credit_raises_error_when_amount_negative(self, test_user_balance, mock_datetime):
        with pytest.raises(ValueError, match="Credit amount must be positive"):
            test_user_balance.credit(Decimal("-100.00"), mock_datetime)

    def test_debit_decreases_balance_and_updates_totals(self, test_user_balance, mock_datetime):
        test_user_balance.current_balance = Decimal("1000.00")
        test_user_balance.total_debited = Decimal("0.00")

        test_user_balance.debit(Decimal("300.00"), mock_datetime)

        assert test_user_balance.current_balance == Decimal("700.00")
        assert test_user_balance.total_debited == Decimal("300.00")
        assert test_user_balance.last_transaction_at == mock_datetime
        assert test_user_balance.updated_at == mock_datetime

    def test_debit_raises_error_when_insufficient_balance(self, test_user_balance, mock_datetime):
        test_user_balance.current_balance = Decimal("100.00")

        with pytest.raises(ValueError, match="Insufficient balance"):
            test_user_balance.debit(Decimal("500.00"), mock_datetime)

    def test_debit_raises_error_when_amount_zero(self, test_user_balance, mock_datetime):
        with pytest.raises(ValueError, match="Debit amount must be positive"):
            test_user_balance.debit(Decimal("0.00"), mock_datetime)

    def test_debit_raises_error_when_amount_negative(self, test_user_balance, mock_datetime):
        with pytest.raises(ValueError, match="Debit amount must be positive"):
            test_user_balance.debit(Decimal("-100.00"), mock_datetime)

    def test_is_negative_returns_true_when_balance_negative(self, test_user_balance):
        test_user_balance.current_balance = Decimal("-50.00")

        assert test_user_balance.is_negative() is True

    def test_is_negative_returns_false_when_balance_positive(self, test_user_balance):
        test_user_balance.current_balance = Decimal("100.00")

        assert test_user_balance.is_negative() is False

    def test_is_zero_returns_true_when_balance_zero(self, test_user_balance):
        test_user_balance.current_balance = Decimal("0.00")

        assert test_user_balance.is_zero() is True

    def test_is_zero_returns_false_when_balance_nonzero(self, test_user_balance):
        test_user_balance.current_balance = Decimal("100.00")

        assert test_user_balance.is_zero() is False

    def test_get_available_balance_returns_current_balance(self, test_user_balance):
        test_user_balance.current_balance = Decimal("1234.56")

        result = test_user_balance.get_available_balance()

        assert result == Decimal("1234.56")

    def test_get_balance_formatted_returns_currency_with_balance(self, test_user_balance):
        test_user_balance.currency = "USD"
        test_user_balance.current_balance = Decimal("1500.75")

        result = test_user_balance.get_balance_formatted()

        assert result == "USD 1500.75"
