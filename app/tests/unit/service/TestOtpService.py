import pytest
from unittest.mock import AsyncMock, Mock, MagicMock
from uuid import uuid4, UUID
from datetime import datetime, timezone, timedelta

from app.application.user.otp.OtpService import OtpService
from app.application.user.otp.OtpDTO import (
    SendOtpRequestDTO,
    ValidateOtpRequestDTO,
    ResendOtpRequestDTO,
    OtpResponseDTO,
    OtpValidationResultDTO
)
from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose, OtpOperation
from app.domain.authentication.Otp import OtpCode, OtpPolicy

class TestOtpService:
    @pytest.fixture
    def mock_storage(self):
        storage = AsyncMock()
        # Setup proper return values
        storage.increment_otp_retry.return_value = 1  # Return int, not AsyncMock
        storage.validate_otp.return_value = True
        storage.mark_otp_used.return_value = True
        storage.delete_otp.return_value = True
        storage.reset_otp.return_value = True
        return storage

    @pytest.fixture
    def mock_repository(self):
        return AsyncMock()

    @pytest.fixture
    def mock_factory(self):
        mock = Mock()
        
        # Mock OtpPolicy
        mock_policy = Mock()
        mock_policy.get_max_retries.return_value = 5
        mock_policy.get_code_length.return_value = 6
        mock_policy.get_expiry_timedelta.return_value = timedelta(minutes=5)
        
        # Mock factory create method
        test_otp = OtpCode(
            id=uuid4(),
            user_id=None,
            original_code="123456",
            code_hash="hashed_123456",
            delivery_target="test@example.com",
            delivery_method=OtpDeliveryMethod.EMAIL,  # Use actual enum
            purpose=OtpPurpose.REGISTRATION,  # Use actual enum
            expired_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_used=False,
            used_at=None
        )
        
        mock.create.return_value = (test_otp, "123456")
        mock.otp_policy = mock_policy
        return mock

    @pytest.fixture
    def mock_limiter(self):
        return AsyncMock()

    @pytest.fixture
    def mock_datetime_utils(self):
        mock = Mock()
        mock.now_utc.return_value = datetime.now(timezone.utc)
        return mock

    @pytest.fixture
    def otp_service(self, mock_storage, mock_repository, mock_factory, mock_limiter, mock_datetime_utils):
        return OtpService(
            storage=mock_storage,
            repository=mock_repository,
            factory=mock_factory,
            limiter=mock_limiter,
            datetime_utils=mock_datetime_utils
        )

    @pytest.mark.asyncio
    async def test_send_otp_success(self, otp_service, mock_storage, mock_limiter, mock_factory):
        """Test successful OTP sending"""
        # Arrange
        request = SendOtpRequestDTO(
            provider_type="email",  # lowercase value
            provider_value="test@example.com",
            purpose="registration",  # lowercase value
            device_fingerprint="device123",
            ip_address="192.168.1.1"
        )
        
        mock_storage.store_otp.return_value = True
        mock_limiter.check_rate_limit.return_value = None
        
        # Act
        result = await otp_service.send_otp(request)
        
        # Assert
        assert isinstance(result, OtpResponseDTO)
        assert result.session_id is not None
        assert result.provider_type == "email"  # enum value
        assert result.retry_count == 0
        
        # Verify rate limit was checked
        mock_limiter.check_rate_limit.assert_called_once()
        
        # Verify OTP was stored
        mock_storage.store_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_otp_rate_limit_exceeded(self, otp_service, mock_limiter):
        """Test OTP sending when rate limit is exceeded"""
        # Arrange
        request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="test@example.com",
            purpose="registration",
            device_fingerprint="device123"
        )
        
        # Mock rate limit exception
        from app.domain.factory.exception.RateLimitExceptions import TooManyRequestsException
        mock_limiter.check_rate_limit.side_effect = TooManyRequestsException(
            retry_after=60,
            limit_type="OTP send"
        )
        
        # Act & Assert
        with pytest.raises(TooManyRequestsException):
            await otp_service.send_otp(request)

    @pytest.mark.asyncio
    async def test_send_otp_storage_failure(self, otp_service, mock_storage, mock_limiter):
        """Test OTP sending when storage fails"""
        # Arrange
        request = SendOtpRequestDTO(
            provider_type="email",
            provider_value="test@example.com",
            purpose="registration"
        )
        
        mock_storage.store_otp.return_value = False
        mock_limiter.check_rate_limit.return_value = None
        
        # Act & Assert
        with pytest.raises(RuntimeError, match="Failed to store OTP in cache"):
            await otp_service.send_otp(request)

    @pytest.mark.asyncio
    async def test_validate_otp_success(self, otp_service, mock_storage, mock_limiter):
        """Test successful OTP validation"""
        # Arrange
        session_id = uuid4()
        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456",  # 6 chars, within limit
            device_fingerprint="device123"
        )
        
        mock_storage_data = {
            "otp_code": "123456",
            "provider_type": "email",  # lowercase value
            "provider_value": "test@example.com",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "retry_count": 0,
            "is_used": False
        }
        
        mock_storage.get_otp.return_value = mock_storage_data
        mock_storage.validate_otp.return_value = True
        
        # Act
        result = await otp_service.validate_otp(request)
        
        # Assert
        assert isinstance(result, OtpValidationResultDTO)
        assert result.is_valid is True
        assert result.session_id == session_id
        assert result.user_data is not None
        
        # Verify OTP was marked as used
        mock_storage.mark_otp_used.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_invalid_code(self, otp_service, mock_storage, mock_limiter, mock_factory):
        """Test OTP validation with invalid code"""
        # Arrange
        session_id = uuid4()
        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="000000",  # Different from stored
            device_fingerprint="device123"
        )
        
        mock_storage_data = {
            "otp_code": "123456",  # Stored OTP
            "provider_type": "email",
            "provider_value": "test@example.com",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "retry_count": 0,
            "is_used": False
        }
        
        mock_storage.get_otp.return_value = mock_storage_data
        mock_storage.validate_otp.return_value = False  # Code doesn't match
        
        # Act
        result = await otp_service.validate_otp(request)
        
        # Assert
        assert result.is_valid is False
        assert "Invalid OTP code" in result.error_message
        assert result.session_id == session_id
        
        # Verify retry was incremented
        mock_storage.increment_otp_retry.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_max_retries_exceeded(self, otp_service, mock_storage, mock_limiter, mock_factory):
        """Test OTP validation when max retries exceeded"""
        # Arrange
        session_id = uuid4()
        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="000000",
            device_fingerprint="device123"
        )
        
        mock_storage_data = {
            "otp_code": "123456",
            "provider_type": "email",
            "provider_value": "test@example.com",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "retry_count": 4,  # Already at 4 retries
            "is_used": False
        }
        
        mock_storage.get_otp.return_value = mock_storage_data
        mock_storage.validate_otp.return_value = False
        mock_storage.increment_otp_retry.return_value = 5  # Now at 5, exceeds max
        
        # Act
        result = await otp_service.validate_otp(request)
        
        # Assert
        assert result.is_valid is False
        assert "Maximum retry attempts exceeded" in result.error_message
        
        # Verify OTP was deleted
        mock_storage.delete_otp.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_validate_otp_session_not_found(self, otp_service, mock_storage, mock_limiter):
        """Test OTP validation when session not found"""
        # Arrange
        session_id = uuid4()
        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456"
        )
        
        mock_storage.get_otp.return_value = None
        
        # Act
        result = await otp_service.validate_otp(request)
        
        # Assert
        assert result.is_valid is False
        assert "OTP session not found" in result.error_message

    @pytest.mark.asyncio
    async def test_validate_otp_already_used(self, otp_service, mock_storage, mock_limiter, mock_factory):
        """Test OTP validation when OTP was already used"""
        # Arrange
        session_id = uuid4()
        request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code="123456"
        )
        
        mock_storage_data = {
            "otp_code": "123456",
            "provider_type": "email",
            "provider_value": "test@example.com",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "retry_count": 0,
            "is_used": True  # Already used
        }
        
        mock_storage.get_otp.return_value = mock_storage_data
        mock_storage.validate_otp.return_value = False  # Will return False because already used
        
        # Act
        result = await otp_service.validate_otp(request)
        
        # Assert
        assert result.is_valid is False
        assert "Invalid OTP code" in result.error_message

    @pytest.mark.asyncio
    async def test_resend_otp_success(self, otp_service, mock_storage, mock_limiter, mock_factory):
        """Test successful OTP resend"""
        # Arrange
        session_id = uuid4()
# Dalam test method test_send_otp_success():
        request = ResendOtpRequestDTO(
            provider_type="email",  # lowercase
            provider_value="test@example.com",
            purpose="registration",  # lowercase  
            device_fingerprint="device123",
            ip_address="192.168.1.1"
        )

        # Mock storage data:
        mock_storage_data = {
            "otp_code": "123456",
            "provider_type": "email",  # lowercase
            "provider_value": "test@example.com",
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "retry_count": 0,
            "is_used": False
        }
        
        mock_storage.get_otp.return_value = mock_storage_data
        
        # Create new OTP for resend
        new_otp = OtpCode(
            id=session_id,  # Same session ID
            user_id=None,
            original_code="654321",
            code_hash="hashed_654321",
            delivery_target="test@example.com",
            delivery_method=OtpDeliveryMethod.EMAIL,
            purpose=OtpPurpose.REGISTRATION,
            expired_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_used=False,
            used_at=None
        )
        
        mock_factory.create.return_value = (new_otp, "654321")
        
        # Act
        result = await otp_service.resend_otp(request)
        
        # Assert
        assert isinstance(result, OtpResponseDTO)
        assert result.session_id == session_id
        assert result.retry_count == 0
        
        # Verify OTP was reset in storage
        mock_storage.reset_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_resend_otp_session_expired(self, otp_service, mock_storage, mock_limiter):
        """Test OTP resend when session expired"""
        # Arrange
        session_id = uuid4()
        request = ResendOtpRequestDTO(
            session_id=session_id,
            device_fingerprint="device123",
            ip_address="192.168.1.1"
        )
        
        mock_storage.get_otp.return_value = None
        
        # Act & Assert
        with pytest.raises(ValueError, match="Session expired"):
            await otp_service.resend_otp(request)

    @pytest.mark.asyncio
    async def test_check_rate_limit(self, otp_service, mock_limiter):
        """Test rate limit checking"""
        # Arrange
        device_fingerprint = "device123"
        
        # Act
        result = await otp_service.check_rate_limit(device_fingerprint)
        
        # Assert
        assert result is True
        mock_limiter.check_rate_limit.assert_called_once_with(
            identifier=device_fingerprint,
            operation=OtpOperation.SEND
        )

    @pytest.mark.asyncio
    async def test_cleanup_expired_otps(self, otp_service):
        """Test cleanup expired OTPs"""
        # Act
        result = await otp_service.cleanup_expired_otps()
        
        # Assert
        assert result == 0

    @pytest.mark.asyncio
    async def test_send_otp_invalid_provider_type(self, otp_service, mock_limiter):
        """Test OTP sending with invalid provider type"""
        # Arrange
        request = SendOtpRequestDTO(
            provider_type="invalid_type",
            provider_value="test@example.com",
            purpose="registration"
        )
        
        mock_limiter.check_rate_limit.return_value = None
        
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid provider type"):
            await otp_service.send_otp(request)