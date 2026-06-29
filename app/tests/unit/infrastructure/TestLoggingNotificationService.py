import pytest
from unittest.mock import patch, ANY
from uuid import uuid4
from datetime import datetime, UTC

from app.infrastructure.notification.LoggingNotificationService import LoggingNotificationService
from app.application.user.notification.NotificationDTO import (
    SendEmailRequestDTO,
    SendOtpEmailRequestDTO,
    SendSmsRequestDTO,
    NotificationResponseDTO
)

class TestLoggingNotificationService:
    @pytest.fixture
    def notification_service(self):
        return LoggingNotificationService()

    @pytest.mark.asyncio
    async def test_send_email_logs_and_returns_response(self, notification_service):
        """Test sending email logs information and returns valid response"""
        # Arrange
        request = SendEmailRequestDTO(
            recipient="test@example.com",
            subject="Test Subject",
            body="Test Body"
        )

        with patch("app.infrastructure.notification.LoggingNotificationService.logger") as mock_logger:
            # Act
            result = await notification_service.send_email(request)

            # Assert
            assert isinstance(result, NotificationResponseDTO)
            assert result.status == "sent"
            assert result.provider == "email"
            assert result.notification_id is not None

            # Verify logging
            mock_logger.info.assert_called_with(
                "Sending Email",
                recipient="test@example.com",
                subject="Test Subject",
                notification_id=str(result.notification_id)
            )

    @pytest.mark.asyncio
    async def test_send_otp_email_logs_and_returns_response(self, notification_service):
        """Test sending OTP email logs information"""
        # Arrange
        request = SendOtpEmailRequestDTO(
            recipient="test@example.com",
            otp_code="123456",
            purpose="registration"
        )

        with patch("app.infrastructure.notification.LoggingNotificationService.logger") as mock_logger:
            # Act
            result = await notification_service.send_otp_email(request)

            # Assert
            assert isinstance(result, NotificationResponseDTO)
            assert result.status == "sent"
            assert result.provider == "email"

            # Verify logging
            mock_logger.info.assert_called_with(
                "Sending OTP Email",
                recipient="test@example.com",
                otp_code="123456",
                validation_url=None,
                notification_id=str(result.notification_id)
            )

    @pytest.mark.asyncio
    async def test_send_sms_logs_and_returns_response(self, notification_service):
        """Test sending SMS logs information"""
        # Arrange
        request = SendSmsRequestDTO(
            recipient="1234567890",
            message="Test Message"
        )

        with patch("app.infrastructure.notification.LoggingNotificationService.logger") as mock_logger:
            # Act
            result = await notification_service.send_sms(request)

            # Assert
            assert isinstance(result, NotificationResponseDTO)
            assert result.status == "sent"
            assert result.provider == "sms"

            # Verify logging
            mock_logger.info.assert_called_with(
                "Sending SMS",
                recipient="1234567890",
                message="Test Message",
                notification_id=str(result.notification_id)
            )
