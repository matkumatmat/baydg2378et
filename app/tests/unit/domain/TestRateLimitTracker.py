from datetime import datetime, timedelta

import pytest

from app.domain.access.RateLimitTracker import RateLimitTracker


@pytest.mark.unit
class TestRateLimitTracker:
    def test_can_proceed_returns_true_when_under_limit(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 5
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime

        result = test_rate_limit_tracker.can_proceed(mock_datetime)

        assert result is True

    def test_can_proceed_returns_false_when_at_limit(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime

        result = test_rate_limit_tracker.can_proceed(mock_datetime)

        assert result is False

    def test_can_proceed_returns_true_when_window_expired(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=120)
        test_rate_limit_tracker.window_duration_seconds = 60

        result = test_rate_limit_tracker.can_proceed(mock_datetime)

        assert result is True

    def test_increment_request_increases_counter(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 5
        test_rate_limit_tracker.window_start = mock_datetime

        test_rate_limit_tracker.increment_request(mock_datetime)

        assert test_rate_limit_tracker.current_requests == 6
        assert test_rate_limit_tracker.updated_at == mock_datetime

    def test_increment_request_resets_window_when_expired(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=120)
        test_rate_limit_tracker.window_duration_seconds = 60

        test_rate_limit_tracker.increment_request(mock_datetime)

        assert test_rate_limit_tracker.current_requests == 1
        assert test_rate_limit_tracker.window_start == mock_datetime

    def test_is_rate_limited_returns_true_when_at_limit(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime

        result = test_rate_limit_tracker.is_rate_limited(mock_datetime)

        assert result is True

    def test_is_rate_limited_returns_false_when_under_limit(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 5
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime

        result = test_rate_limit_tracker.is_rate_limited(mock_datetime)

        assert result is False

    def test_is_rate_limited_returns_false_when_window_expired(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=120)
        test_rate_limit_tracker.window_duration_seconds = 60

        result = test_rate_limit_tracker.is_rate_limited(mock_datetime)

        assert result is False

    def test_get_retry_after_seconds_returns_correct_value(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=30)
        test_rate_limit_tracker.window_duration_seconds = 60

        result = test_rate_limit_tracker.get_retry_after_seconds(mock_datetime)

        assert result == 30

    def test_get_retry_after_seconds_returns_zero_when_not_limited(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 5
        test_rate_limit_tracker.max_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime

        result = test_rate_limit_tracker.get_retry_after_seconds(mock_datetime)

        assert result == 0

    def test_reset_if_needed_resets_when_window_expired(self, test_rate_limit_tracker, mock_datetime):
        test_rate_limit_tracker.current_requests = 10
        test_rate_limit_tracker.window_start = mock_datetime - timedelta(seconds=120)
        test_rate_limit_tracker.window_duration_seconds = 60

        test_rate_limit_tracker.reset_if_needed(mock_datetime)

        assert test_rate_limit_tracker.current_requests == 0
        assert test_rate_limit_tracker.window_start == mock_datetime

    def test_reset_if_needed_does_nothing_when_window_active(self, test_rate_limit_tracker, mock_datetime):
        original_requests = 5
        original_window_start = mock_datetime
        test_rate_limit_tracker.current_requests = original_requests
        test_rate_limit_tracker.window_start = original_window_start
        test_rate_limit_tracker.window_duration_seconds = 60

        test_rate_limit_tracker.reset_if_needed(mock_datetime + timedelta(seconds=30))

        assert test_rate_limit_tracker.current_requests == original_requests
        assert test_rate_limit_tracker.window_start == original_window_start

    def test_get_remaining_requests_returns_correct_value(self, test_rate_limit_tracker):
        test_rate_limit_tracker.current_requests = 7
        test_rate_limit_tracker.max_requests = 10

        result = test_rate_limit_tracker.get_remaining_requests()

        assert result == 3

    def test_get_remaining_requests_returns_zero_when_over_limit(self, test_rate_limit_tracker):
        test_rate_limit_tracker.current_requests = 12
        test_rate_limit_tracker.max_requests = 10

        result = test_rate_limit_tracker.get_remaining_requests()

        assert result == 0
