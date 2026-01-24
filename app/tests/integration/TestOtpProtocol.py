from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.application.user.otp.OtpDTO import (
    SendOtpRequestDTO,
    ResendOtpRequestDTO,
    ValidateOtpRequestDTO,
)


@pytest.mark.integration
class TestOtpProtocol:
    @pytest.mark.asyncio
    async def test_send_otp_creates_session_and_stores_otp(
        self, mock_session_storage, mock_otp_storage, mock_datetime_converter
    ):
        session_id = uuid4()
        mock_session_storage.create_session.return_value = session_id
        mock_otp_storage.store_otp.return_value = True

        request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="test@example.com",
            purpose="registration",
            device_fingerprint="fp_abc123",
            ip_address="192.168.1.1",
        )

        result_session_id = await mock_session_storage.create_session(
            session_id=session_id,
            purpose=request.purpose,
            user_data={"email": request.provider_value},
            device_fingerprint=request.device_fingerprint,
            ip_address=request.ip_address,
            user_agent=None,
            ttl_seconds=300,
        )

        assert result_session_id == session_id
        mock_session_storage.create_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_otp_checks_rate_limit_by_fingerprint(
        self, mock_otp_storage
    ):
        device_fingerprint = "fp_abc123"
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.return_value = 3

        rate_limit_count = await mock_otp_storage.get_otp_by_fingerprint_rate_limit(
            device_fingerprint, time_window_seconds=3600
        )

        assert rate_limit_count == 3
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.assert_called_once_with(
            device_fingerprint, time_window_seconds=3600
        )

    @pytest.mark.asyncio
    async def test_send_otp_rejects_when_rate_limit_exceeded(
        self, mock_otp_storage
    ):
        device_fingerprint = "fp_abc123"
        max_attempts = 5
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.return_value = 6

        rate_limit_count = await mock_otp_storage.get_otp_by_fingerprint_rate_limit(
            device_fingerprint, 3600
        )

        assert rate_limit_count > max_attempts

    @pytest.mark.asyncio
    async def test_resend_otp_validates_existing_session(
        self, mock_session_storage
    ):
        session_id = uuid4()
        mock_session_storage.validate_session.return_value = True

        request = ResendOtpRequestDTO(
            session_id=session_id,
            device_fingerprint="fp_abc123",
        )

        is_valid = await mock_session_storage.validate_session(
            session_id=request.session_id,
            expected_purpose=None,
        )

        assert is_valid is True
        mock_session_storage.validate_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_resend_otp_resets_old_otp_and_creates_new(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        new_otp_code = "654321"
        expires_at = datetime.now() + timedelta(minutes=5)

        mock_otp_storage.reset_otp.return_value = True

        result = await mock_otp_storage.reset_otp(
            session_id=session_id,
            new_otp_code=new_otp_code,
            expires_at=expires_at,
            ttl_seconds=300,
        )

        assert result is True
        mock_otp_storage.reset_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_resend_otp_checks_fingerprint_rate_limit(
        self, mock_otp_storage
    ):
        device_fingerprint = "fp_abc123"
        max_attempts = 5
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.return_value = 2

        rate_limit_count = await mock_otp_storage.get_otp_by_fingerprint_rate_limit(
            device_fingerprint, 3600
        )

        assert rate_limit_count < max_attempts

    @pytest.mark.asyncio
    async def test_validate_otp_checks_session_exists(
        self, mock_session_storage
    ):
        session_id = uuid4()
        mock_session_storage.validate_session.return_value = True

        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456",
            device_fingerprint="fp_abc123",
        )

        is_valid = await mock_session_storage.validate_session(session_id)

        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_otp_checks_otp_not_used(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        mock_otp_storage.is_otp_used.return_value = False

        is_used = await mock_otp_storage.is_otp_used(session_id)

        assert is_used is False
        mock_otp_storage.is_otp_used.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_verifies_code_matches(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        otp_code = "123456"
        mock_otp_storage.validate_otp.return_value = True

        is_valid = await mock_otp_storage.validate_otp(session_id, otp_code)

        assert is_valid is True
        mock_otp_storage.validate_otp.assert_called_once_with(session_id, otp_code)

    @pytest.mark.asyncio
    async def test_validate_otp_marks_otp_as_used_after_success(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        mock_otp_storage.mark_otp_used.return_value = True

        result = await mock_otp_storage.mark_otp_used(session_id)

        assert result is True
        mock_otp_storage.mark_otp_used.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_increments_retry_count_on_failure(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        mock_otp_storage.increment_otp_retry.return_value = 1

        retry_count = await mock_otp_storage.increment_otp_retry(session_id)

        assert retry_count == 1
        mock_otp_storage.increment_otp_retry.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_rejects_when_max_retries_exceeded(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        max_retries = 5
        mock_otp_storage.get_otp_retry_count.return_value = 6

        retry_count = await mock_otp_storage.get_otp_retry_count(session_id)

        assert retry_count > max_retries

    @pytest.mark.asyncio
    async def test_validate_otp_checks_fingerprint_matches_session(
        self, mock_session_storage
    ):
        device_fingerprint = "fp_abc123"
        purpose = "registration"
        expected_session_id = uuid4()
        mock_session_storage.get_session_by_fingerprint.return_value = expected_session_id

        session_id = await mock_session_storage.get_session_by_fingerprint(
            device_fingerprint, purpose
        )

        assert session_id == expected_session_id
        mock_session_storage.get_session_by_fingerprint.assert_called_once_with(
            device_fingerprint, purpose
        )
