from datetime import datetime, timedelta

import pytest

from app.domain.access.QuotaUsage import QuotaUsage
from app.domain.factory.object.ValueObject import QuotaResetPeriod


@pytest.mark.unit
class TestQuotaUsage:
    def test_has_quota_available_returns_true_when_under_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 10
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.has_quota_available() is True

    def test_has_quota_available_returns_false_when_at_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 50
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.has_quota_available() is False

    def test_has_quota_available_returns_false_when_over_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 51
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.has_quota_available() is False

    def test_get_remaining_quota_returns_correct_value(self, test_quota_usage):
        test_quota_usage.current_usage = 10
        test_quota_usage.quota_limit = 50

        result = test_quota_usage.get_remaining_quota()

        assert result == 40

    def test_get_remaining_quota_returns_zero_when_over_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 60
        test_quota_usage.quota_limit = 50

        result = test_quota_usage.get_remaining_quota()

        assert result == 0

    def test_increment_usage_increases_current_usage(self, test_quota_usage):
        test_quota_usage.current_usage = 10

        test_quota_usage.increment_usage(5)

        assert test_quota_usage.current_usage == 15

    def test_increment_usage_defaults_to_one(self, test_quota_usage):
        test_quota_usage.current_usage = 10

        test_quota_usage.increment_usage()

        assert test_quota_usage.current_usage == 11

    def test_is_over_quota_returns_true_when_at_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 50
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.is_over_quota() is True

    def test_is_over_quota_returns_true_when_over_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 51
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.is_over_quota() is True

    def test_is_over_quota_returns_false_when_under_limit(self, test_quota_usage):
        test_quota_usage.current_usage = 10
        test_quota_usage.quota_limit = 50

        assert test_quota_usage.is_over_quota() is False

    def test_should_reset_returns_true_when_time_passed(self, test_quota_usage, mock_datetime):
        test_quota_usage.reset_at = mock_datetime - timedelta(hours=1)

        result = test_quota_usage.should_reset(mock_datetime)

        assert result is True

    def test_should_reset_returns_false_when_time_not_passed(self, test_quota_usage, mock_datetime):
        test_quota_usage.reset_at = mock_datetime + timedelta(hours=1)

        result = test_quota_usage.should_reset(mock_datetime)

        assert result is False

    def test_reset_usage_clears_usage_and_updates_reset_time(self, test_quota_usage, mock_datetime):
        test_quota_usage.current_usage = 45
        test_quota_usage.period = QuotaResetPeriod.DAILY

        test_quota_usage.reset_usage(mock_datetime)

        assert test_quota_usage.current_usage == 0
        assert test_quota_usage.reset_at == mock_datetime + timedelta(days=1)
        assert test_quota_usage.updated_at == mock_datetime

    def test_calculate_next_reset_daily_adds_one_day(self, test_quota_usage, mock_datetime):
        test_quota_usage.period = QuotaResetPeriod.DAILY

        result = test_quota_usage._calculate_next_reset(mock_datetime)

        assert result == mock_datetime + timedelta(days=1)

    def test_calculate_next_reset_monthly_adds_one_month(self, test_quota_usage):
        test_quota_usage.period = QuotaResetPeriod.MONTHLY
        from_time = datetime(2025, 1, 15, 10, 30, 0)

        result = test_quota_usage._calculate_next_reset(from_time)

        assert result == datetime(2025, 2, 1, 10, 30, 0)

    def test_calculate_next_reset_monthly_handles_december(self, test_quota_usage):
        test_quota_usage.period = QuotaResetPeriod.MONTHLY
        from_time = datetime(2025, 12, 15, 10, 30, 0)

        result = test_quota_usage._calculate_next_reset(from_time)

        assert result == datetime(2026, 1, 1, 10, 30, 0)

    def test_calculate_next_reset_yearly_adds_one_year(self, test_quota_usage):
        test_quota_usage.period = QuotaResetPeriod.YEARLY
        from_time = datetime(2025, 6, 15, 10, 30, 0)

        result = test_quota_usage._calculate_next_reset(from_time)

        assert result == datetime(2026, 1, 1, 10, 30, 0)

    def test_get_usage_percentage_returns_correct_value(self, test_quota_usage):
        test_quota_usage.current_usage = 25
        test_quota_usage.quota_limit = 100

        result = test_quota_usage.get_usage_percentage()

        assert result == 25.0

    def test_get_usage_percentage_returns_100_when_limit_zero(self, test_quota_usage):
        test_quota_usage.current_usage = 10
        test_quota_usage.quota_limit = 0

        result = test_quota_usage.get_usage_percentage()

        assert result == 100.0
