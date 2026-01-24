from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.application.user.otp.OtpDTO import (
    SendOtpRequestDTO,
    ResendOtpRequestDTO,
    ValidateOtpRequestDTO,
    OtpResponseDTO,
    OtpValidationResultDTO,
)


@pytest.mark.unit
class TestSendOtpRequestDTO:
    def test_valid_send_otp_request_creates_successfully(self):
        data = {
            "provider_type": "email",
            "provider_value": "test@example.com",
            "purpose": "registration",
            "device_fingerprint": "abc123",
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0",
        }

        dto = SendOtpRequestDTO(**data)

        assert dto.provider_type == "email"
        assert dto.provider_value == "test@example.com"
        assert dto.purpose == "registration"

    def test_send_otp_request_fails_with_short_provider_type(self):
        data = {
            "provider_type": "em",
            "provider_value": "test@example.com",
            "purpose": "registration",
        }

        with pytest.raises(ValidationError):
            SendOtpRequestDTO(**data)

    def test_send_otp_request_fails_with_short_provider_value(self):
        data = {
            "provider_type": "email",
            "provider_value": "ab",
            "purpose": "registration",
        }

        with pytest.raises(ValidationError):
            SendOtpRequestDTO(**data)

    def test_send_otp_request_fails_with_short_purpose(self):
        data = {
            "provider_type": "email",
            "provider_value": "test@example.com",
            "purpose": "re",
        }

        with pytest.raises(ValidationError):
            SendOtpRequestDTO(**data)

    def test_send_otp_request_optional_fields_can_be_none(self):
        data = {
            "provider_type": "email",
            "provider_value": "test@example.com",
            "purpose": "registration",
        }

        dto = SendOtpRequestDTO(**data)

        assert dto.device_fingerprint is None
        assert dto.ip_address is None
        assert dto.user_agent is None


@pytest.mark.unit
class TestResendOtpRequestDTO:
    def test_valid_resend_otp_request_creates_successfully(self):
        session_id = uuid4()
        data = {
            "session_id": session_id,
            "device_fingerprint": "abc123",
            "ip_address": "192.168.1.1",
        }

        dto = ResendOtpRequestDTO(**data)

        assert dto.session_id == session_id
        assert dto.device_fingerprint == "abc123"

    def test_resend_otp_request_optional_fields_can_be_none(self):
        data = {
            "session_id": uuid4(),
        }

        dto = ResendOtpRequestDTO(**data)

        assert dto.device_fingerprint is None
        assert dto.ip_address is None


@pytest.mark.unit
class TestValidateOtpRequestDTO:
    def test_valid_validate_otp_request_creates_successfully(self):
        session_id = uuid4()
        data = {
            "session_id": session_id,
            "otp_code": "123456",
            "device_fingerprint": "abc123",
        }

        dto = ValidateOtpRequestDTO(**data)

        assert dto.session_id == session_id
        assert dto.otp_code == "123456"
        assert dto.device_fingerprint == "abc123"

    def test_validate_otp_request_fails_with_short_otp(self):
        data = {
            "session_id": uuid4(),
            "otp_code": "123",
        }

        with pytest.raises(ValidationError):
            ValidateOtpRequestDTO(**data)

    def test_validate_otp_request_fails_with_long_otp(self):
        data = {
            "session_id": uuid4(),
            "otp_code": "123456789",
        }

        with pytest.raises(ValidationError):
            ValidateOtpRequestDTO(**data)


@pytest.mark.unit
class TestOtpResponseDTO:
    def test_valid_otp_response_creates_successfully(self):
        session_id = uuid4()
        expires_at = datetime(2025, 1, 23, 12, 0, 0)
        data = {
            "session_id": session_id,
            "provider_type": "email",
            "expires_at": expires_at,
            "retry_count": 0,
            "max_retry_allowed": 5,
        }

        dto = OtpResponseDTO(**data)

        assert dto.session_id == session_id
        assert dto.provider_type == "email"
        assert dto.expires_at == expires_at
        assert dto.retry_count == 0
        assert dto.max_retry_allowed == 5


@pytest.mark.unit
class TestOtpValidationResultDTO:
    def test_valid_otp_validation_result_success(self):
        session_id = uuid4()
        data = {
            "is_valid": True,
            "session_id": session_id,
            "user_data": {"email": "test@example.com"},
            "error_message": None,
        }

        dto = OtpValidationResultDTO(**data)

        assert dto.is_valid is True
        assert dto.session_id == session_id
        assert dto.user_data == {"email": "test@example.com"}
        assert dto.error_message is None

    def test_valid_otp_validation_result_failure(self):
        session_id = uuid4()
        data = {
            "is_valid": False,
            "session_id": session_id,
            "user_data": None,
            "error_message": "Invalid OTP code",
        }

        dto = OtpValidationResultDTO(**data)

        assert dto.is_valid is False
        assert dto.user_data is None
        assert dto.error_message == "Invalid OTP code"
