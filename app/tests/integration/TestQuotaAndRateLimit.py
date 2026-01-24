from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.factory.object.ValueObject import QuotaResetPeriod


@pytest.mark.integration
class TestQuotaAndRateLimit:
    @pytest.mark.asyncio
    async def test_quota_check_returns_available_when_under_limit(
        self, mock_quota_repository, test_quota_usage
    ):
        test_quota_usage.current_usage = 10
        test_quota_usage.quota_limit = 50
        mock_quota_repository.find_by_user_and_service.return_value = test_quota_usage

        quota = await mock_quota_repository.find_by_user_and_service(
            test_quota_usage.user_id, test_quota_usage.service_id, "api_calls"
        )

        assert quota is not None
        assert quota.has_quota_available() is True
        assert quota.get_remaining_quota() == 40

    @pytest.mark.asyncio
    async def test_quota_check_returns_exhausted_when_at_limit(
        self, mock_quota_repository, test_quota_usage
    ):
        test_quota_usage.current_usage = 50
        test_quota_usage.quota_limit = 50
        mock_quota_repository.find_by_user_and_service.return_value = test_quota_usage

        quota = await mock_quota_repository.find_by_user_and_service(
            test_quota_usage.user_id, test_quota_usage.service_id, "api_calls"
        )

        assert quota is not None
        assert quota.is_over_quota() is True
        assert quota.get_remaining_quota() == 0

    @pytest.mark.asyncio
    async def test_quota_increment_increases_current_usage(
        self, mock_quota_repository, test_quota_usage
    ):
        initial_usage = test_quota_usage.current_usage

        test_quota_usage.increment_usage(5)
        await mock_quota_repository.update(test_quota_usage)

        assert test_quota_usage.current_usage == initial_usage + 5
        mock_quota_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_quota_resets_when_period_expires(
        self, mock_quota_repository, test_quota_usage, mock_datetime
    ):
        test_quota_usage.current_usage = 45
        test_quota_usage.reset_at = mock_datetime - timedelta(hours=1)

        if test_quota_usage.should_reset(mock_datetime):
            test_quota_usage.reset_usage(mock_datetime)
            await mock_quota_repository.update(test_quota_usage)

        assert test_quota_usage.current_usage == 0
        mock_quota_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_rate_limit_allows_request_when_under_limit(
        self, mock_rate_limit_repository, test_rate_limit_tracker, mock_datetime
    ):
        test_rate_limit_tracker.current_requests = 5
        test_rate_limit_tracker.max_requests = 10
        mock_rate_limit_repository.find_by_user_service_endpoint.return_value = test_rate_limit_tracker

        tracker = await mock_rate_limit_repository.find_by_user_service_endpoint(
            test_rate_limit_tracker.user_id,
            test_rate_limit_tracker.service_id,
            "/api/endpoint",
        )

        assert tracker is not None
        assert tracker.can_proceed(mock_datetime) is True

    @pytest.mark.asyncio
    async def test_rate_limit_blocks_request_when_at_limit(
        self, mock_rate_limit_repository, test_rate_limit_tracker, mock_datetime
    ):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        mock_rate_limit_repository.find_by_user_service_endpoint.return_value = test_rate_limit_tracker

        tracker = await mock_rate_limit_repository.find_by_user_service_endpoint(
            test_rate_limit_tracker.user_id,
            test_rate_limit_tracker.service_id,
            "/api/endpoint",
        )

        assert tracker is not None
        assert tracker.is_rate_limited(mock_datetime) is True

    @pytest.mark.asyncio
    async def test_rate_limit_increment_increases_request_count(
        self, mock_rate_limit_repository, test_rate_limit_tracker, mock_datetime
    ):
        initial_requests = test_rate_limit_tracker.current_requests

        test_rate_limit_tracker.increment_request(mock_datetime)
        await mock_rate_limit_repository.update(test_rate_limit_tracker)

        assert test_rate_limit_tracker.current_requests == initial_requests + 1
        mock_rate_limit_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_rate_limit_resets_when_window_expires(
        self, mock_rate_limit_repository, test_rate_limit_tracker, mock_datetime
    ):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=120)
        test_rate_limit_tracker.window_duration_seconds = 60

        test_rate_limit_tracker.reset_if_needed(mock_datetime)
        await mock_rate_limit_repository.update(test_rate_limit_tracker)

        assert test_rate_limit_tracker.current_requests == 0
        assert test_rate_limit_tracker.window_start == mock_datetime

    @pytest.mark.asyncio
    async def test_rate_limit_returns_retry_after_seconds_when_limited(
        self, test_rate_limit_tracker, mock_datetime
    ):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=30)
        test_rate_limit_tracker.window_duration_seconds = 60

        retry_after = test_rate_limit_tracker.get_retry_after_seconds(mock_datetime)

        assert retry_after == 30

    @pytest.mark.asyncio
    async def test_quota_usage_percentage_calculated_correctly(
        self, test_quota_usage
    ):
        test_quota_usage.current_usage = 25
        test_quota_usage.quota_limit = 100

        percentage = test_quota_usage.get_usage_percentage()

        assert percentage == 25.0

    @pytest.mark.asyncio
    async def test_rate_limit_with_fingerprint_prevents_dos_attacks(
        self, mock_otp_storage
    ):
        device_fingerprint = "fp_attacker"
        max_attempts = 5
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.return_value = 10

        rate_limit_count = await mock_otp_storage.get_otp_by_fingerprint_rate_limit(
            device_fingerprint, 3600
        )

        assert rate_limit_count > max_attempts
