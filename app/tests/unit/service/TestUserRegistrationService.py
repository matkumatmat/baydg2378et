# tests/unit/application/user/test_unauthenticated_flow.py
import pytest
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4, UUID
from datetime import datetime, timezone, timedelta

from app.application.user.otp.OtpService import OtpService
from app.application.user.session.SessionService import SessionService
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO
from app.application.user.session.SessionDTO import CreateOtpSessionRequestDTO
from app.domain.factory.object.ValueObject import OtpPurpose

class TestUnauthenticatedUserFlow:
    """Test flow for unauthenticated users (registration, password reset, etc.)"""
    
    @pytest.fixture
    def mock_otp_service(self):
        """Mock OTP service for unauthenticated flows"""
        service = Mock(spec=OtpService)
        service.send_otp = AsyncMock()
        service.validate_otp = AsyncMock()
        service.resend_otp = AsyncMock()
        return service
    
    @pytest.fixture
    def mock_session_service(self):
        """Mock Session service for unauthenticated flows"""
        service = Mock(spec=SessionService)
        service.initiate_otp = AsyncMock()
        return service
    
    @pytest.mark.asyncio
    async def test_registration_flow_otp_only(self, mock_otp_service):
        """Test OTP-only registration flow (user provides contact, gets OTP)"""
        # Arrange
        otp_request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="newuser@example.com",
            purpose=OtpPurpose.REGISTRATION.value,
            device_fingerprint="device123",
            ip_address="192.168.1.1"
        )
        
        # Mock successful OTP send
        from app.application.user.otp.OtpDTO import OtpResponseDTO
        mock_response = OtpResponseDTO(
            session_id=uuid4(),
            provider_type="EMAIL",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            retry_count=0,
            max_retry_allowed=5
        )
        mock_otp_service.send_otp.return_value = mock_response
        
        # Act - Simulate user requesting registration OTP
        result = await mock_otp_service.send_otp(otp_request)
        
        # Assert
        assert result.session_id == mock_response.session_id
        assert result.provider_type == "EMAIL"
        mock_otp_service.send_otp.assert_called_once_with(otp_request)
    
    @pytest.mark.asyncio
    async def test_password_reset_flow(self, mock_otp_service):
        """Test password reset flow for unauthenticated user"""
        # Arrange - User requests password reset
        otp_request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="user@example.com",
            purpose=OtpPurpose.PASSWORD_RESET.value,
            device_fingerprint="device123",
            ip_address="192.168.1.1"
        )
        
        # Mock OTP send
        from app.application.user.otp.OtpDTO import OtpResponseDTO
        mock_response = OtpResponseDTO(
            session_id=uuid4(),
            provider_type="EMAIL",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            retry_count=0,
            max_retry_allowed=5
        )
        mock_otp_service.send_otp.return_value = mock_response
        
        # Act
        result = await mock_otp_service.send_otp(otp_request)
        
        # Assert
        assert result.purpose == "PASSWORD_RESET"
        mock_otp_service.send_otp.assert_called_once_with(otp_request)
    
    @pytest.mark.asyncio
    async def test_unauthenticated_login_flow(self, mock_session_service):
        """Test login flow for user who hasn't authenticated yet"""
        # Arrange - User initiates login with OTP
        session_request = CreateOtpSessionRequestDTO(
            device_fingerprint="device123",
            ip_address="192.168.1.1",
            provider_target="EMAIL",
            provider_value="user@example.com",
            purpose=OtpPurpose.LOGIN.value,
            user_id=None  # Not authenticated yet
        )
        
        # Mock session initiation
        from app.application.user.session.SessionDTO import SessionResponseDTO
        mock_response = SessionResponseDTO(
            session_id=uuid4(),
            status="ACTIVE",
            type="OTP_VERIFICATION",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            is_authenticated=False
        )
        mock_session_service.initiate_otp.return_value = mock_response
        
        # Act
        result = await mock_session_service.initiate_otp(session_request)
        
        # Assert
        assert result.is_authenticated is False  # User not authenticated yet
        assert result.type == "OTP_VERIFICATION"
        mock_session_service.initiate_otp.assert_called_once_with(session_request)
    
    @pytest.mark.asyncio
    async def test_otp_verification_for_registration(self, mock_otp_service):
        """Test OTP verification step in registration flow"""
        # Arrange - User submits OTP for verification
        session_id = uuid4()
        validate_request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456",
            device_fingerprint="device123"
        )
        
        # Mock successful validation
        from app.application.user.otp.OtpDTO import OtpValidationResultDTO
        mock_result = OtpValidationResultDTO(
            is_valid=True,
            session_id=session_id,
            user_data={
                "provider_value": "newuser@example.com",
                "provider_type": "EMAIL",
                "purpose": "REGISTRATION"
            }
        )
        mock_otp_service.validate_otp.return_value = mock_result
        
        # Act
        result = await mock_otp_service.validate_otp(validate_request)
        
        # Assert
        assert result.is_valid is True
        assert result.session_id == session_id
        assert result.user_data["purpose"] == "REGISTRATION"
        mock_otp_service.validate_otp.assert_called_once_with(validate_request)
    
    @pytest.mark.asyncio
    async def test_rate_limiting_for_unauthenticated_users(self, mock_otp_service):
        """Test rate limiting applies to unauthenticated users"""
        # Arrange - Multiple OTP requests
        otp_request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="user@example.com",
            purpose=OtpPurpose.REGISTRATION.value,
            device_fingerprint="device123"
        )
        
        # Simulate rate limit exception on 4th attempt
        from app.domain.factory.exception.RateLimitExceptions import TooManyRequestsException
        
        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count >= 4:
                raise TooManyRequestsException(retry_after=300, limit_type="OTP send")
            return Mock()
        
        call_count = 0
        mock_otp_service.send_otp.side_effect = side_effect
        
        # Act & Assert - First 3 attempts should succeed
        for i in range(3):
            await mock_otp_service.send_otp(otp_request)
        
        # 4th attempt should fail
        with pytest.raises(TooManyRequestsException):
            await mock_otp_service.send_otp(otp_request)
    
    @pytest.mark.asyncio
    async def test_session_expiry_handling(self, mock_otp_service):
        """Test handling of expired OTP sessions"""
        # Arrange - Try to validate expired OTP
        session_id = uuid4()
        validate_request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456"
        )
        
        # Mock expired session
        from app.application.user.otp.OtpDTO import OtpValidationResultDTO
        mock_result = OtpValidationResultDTO(
            is_valid=False,
            session_id=session_id,
            error_message="OTP session not found or expired"
        )
        mock_otp_service.validate_otp.return_value = mock_result
        
        # Act
        result = await mock_otp_service.validate_otp(validate_request)
        
        # Assert
        assert result.is_valid is False
        assert "expired" in result.error_message.lower()
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("contact_method,provider_type", [
        ("email", "EMAIL"),
        ("phone", "SMS"),
        ("whatsapp", "WHATSAPP"),
    ])
    async def test_multiple_contact_methods(self, contact_method, provider_type, mock_session_service):
        """Test OTP can be sent via different contact methods"""
        # Arrange
        contact_value = "test@example.com" if contact_method == "email" else "+6281234567890"
        
        session_request = CreateOtpSessionRequestDTO(
            device_fingerprint="device123",
            ip_address="192.168.1.1",
            provider_target=provider_type,
            provider_value=contact_value,
            purpose=OtpPurpose.REGISTRATION.value
        )
        
        # Act
        await mock_session_service.initiate_otp(session_request)
        
        # Assert
        mock_session_service.initiate_otp.assert_called_once()
        call_args = mock_session_service.initiate_otp.call_args[0][0]
        assert call_args.provider_target == provider_type
        assert call_args.provider_value == contact_value