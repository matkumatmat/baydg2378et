import pytest
from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from datetime import datetime, timezone, timedelta, UTC

from app.application.user.register.UserRegistrationService import UserRegistrationService
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import OtpResponseDTO, OtpValidationResultDTO
from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import OtpPurpose
from app.domain.session.SessionDomain import SessionDomain

class TestUserRegistrationService:
    @pytest.fixture
    def mock_user_repository(self):
        repo = AsyncMock()
        repo.find_by_email.return_value = None
        repo.find_by_phone.return_value = None
        return repo

    @pytest.fixture
    def mock_session_repository(self):
        return AsyncMock()

    @pytest.fixture
    def mock_otp_service(self):
        service = AsyncMock()
        return service

    @pytest.fixture
    def mock_password_hasher(self):
        hasher = Mock()
        hasher.hash_password.return_value = "hashed_password"
        return hasher

    @pytest.fixture
    def mock_uuid_generator(self):
        generator = Mock()
        generator.generate.side_effect = [uuid4(), uuid4(), uuid4()] # user_id, session_id, etc.
        return generator

    @pytest.fixture
    def mock_datetime_utils(self):
        utils = Mock()
        now = datetime.now(UTC)
        utils.now_utc.return_value = now
        utils.add_timedelta.side_effect = lambda dt, delta: dt + delta
        return utils

    @pytest.fixture
    def mock_uow(self):
        uow = AsyncMock()
        uow.__aenter__.return_value = uow
        uow.__aexit__.return_value = None
        return uow

    @pytest.fixture
    def registration_service(
        self,
        mock_user_repository,
        mock_session_repository,
        mock_otp_service,
        mock_password_hasher,
        mock_uuid_generator,
        mock_datetime_utils,
        mock_uow
    ):
        return UserRegistrationService(
            user_repository=mock_user_repository,
            session_repository=mock_session_repository,
            otp_service=mock_otp_service,
            password_hasher=mock_password_hasher,
            uuid_generator=mock_uuid_generator,
            datetime_utils=mock_datetime_utils,
            uow=mock_uow
        )

    @pytest.mark.asyncio
    async def test_execute_success(
        self,
        registration_service,
        mock_user_repository,
        mock_session_repository,
        mock_otp_service,
        mock_uuid_generator,
        mock_uow
    ):
        """Test successful user registration flow"""
        # Arrange
        request = RegisterUserRequestDTO(
            username="testuser",
            email="test@example.com",
            password="password123",
            device_fingerprint="device123",
            ip_address="192.168.1.1",
            region="US"
        )

        session_id = uuid4()
        # Mock UUID generation: first for user, second for session
        mock_uuid_generator.generate.side_effect = [uuid4(), session_id]

        mock_otp_response = OtpResponseDTO(
            session_id=session_id,
            provider_type="email",
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
            retry_count=0,
            max_retry_allowed=5
        )
        mock_otp_service.send_otp.return_value = mock_otp_response

        # Act
        user_id, result_session_id = await registration_service.execute(request)

        # Assert
        assert result_session_id == session_id
        
        # Verify User was saved
        mock_user_repository.save.assert_called_once()
        saved_user = mock_user_repository.save.call_args[0][0]
        assert isinstance(saved_user, User)
        assert saved_user.email == "test@example.com"
        assert saved_user.is_active is False # Not verified yet

        # Verify Session was saved BEFORE OTP
        mock_session_repository.save.assert_called_once()
        saved_session = mock_session_repository.save.call_args[0][0]
        assert isinstance(saved_session, SessionDomain)
        assert saved_session.id == session_id
        assert saved_session.payload["purpose"] == OtpPurpose.REGISTRATION.value
        
        # Verify OTP sent with correct session_id
        mock_otp_service.send_otp.assert_called_once()
        otp_request = mock_otp_service.send_otp.call_args[0][0]
        assert otp_request.session_id == session_id
        assert otp_request.user_id == saved_user.id
        
        # Verify UOW committed
        mock_uow.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_duplicate_email(
        self,
        registration_service,
        mock_user_repository
    ):
        """Test registration with existing email"""
        # Arrange
        request = RegisterUserRequestDTO(
            username="testuser",
            email="existing@example.com",
            password="password123"
        )
        
        mock_user_repository.find_by_email.return_value = User(
            id=uuid4(),
            username="existing",
            email="existing@example.com",
            password="hash",
            is_active=True,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            deleted=False,
            is_verified=True,
            phone=None,
            region="US",
            company="Company",
            actived_at=None,
            inactived_at=None,
            verified_at=None
        )

        # Act & Assert
        with pytest.raises(ValueError, match="Email already registered"):
            await registration_service.execute(request)

    @pytest.mark.asyncio
    async def test_verify_registration_success(
        self,
        registration_service,
        mock_user_repository,
        mock_otp_service,
        mock_uow
    ):
        """Test successful registration verification"""
        # Arrange
        user_id = uuid4()
        session_id = uuid4()
        otp_code = "123456"
        
        mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(
            is_valid=True,
            session_id=session_id
        )
        
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            password="hash",
            is_active=False,
            is_verified=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            deleted=False,
            phone=None,
            region="US",
            company="Company",
            actived_at=None,
            inactived_at=None,
            verified_at=None
        )
        mock_user_repository.find_by_id.return_value = user

        # Act
        await registration_service.verify_registration(user_id, session_id, otp_code)

        # Assert
        # Verify user updated
        assert user.is_verified is True
        assert user.is_active is True
        
        # Verify save/update called
        if hasattr(mock_user_repository, 'update'):
             mock_user_repository.update.assert_called_once_with(user)
        else:
             mock_user_repository.save.assert_called_once_with(user)

        mock_uow.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_registration_invalid_otp(
        self,
        registration_service,
        mock_otp_service
    ):
        """Test verification with invalid OTP"""
        # Arrange
        mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(
            is_valid=False,
            session_id=uuid4(),
            error_message="Invalid OTP"
        )

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid OTP"):
            await registration_service.verify_registration(uuid4(), uuid4(), "000000")

    @pytest.mark.asyncio
    async def test_resend_verification_otp_success(
        self,
        registration_service,
        mock_user_repository,
        mock_session_repository,
        mock_otp_service,
        mock_uuid_generator
    ):
        """Test resend verification OTP"""
        # Arrange
        user_id = uuid4()
        user = User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            password="hash",
            is_active=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            deleted=False,
            is_verified=False,
            phone=None,
            region="US",
            company="Company",
            actived_at=None,
            inactived_at=None,
            verified_at=None
        )
        mock_user_repository.find_by_id.return_value = user
        
        session_id = uuid4()
        # Ensure that the generator generates a predictable ID for the new session
        # The service calls generate() to create a new session ID.
        # It seems the service calls generate() multiple times or the mock is exhausted?
        # Let's ensure it returns session_id when called.
        mock_uuid_generator.generate.return_value = session_id
        # Also need to reset mock side_effect from previous tests or setup if it persists
        mock_uuid_generator.generate.side_effect = None

        # Act
        await registration_service.resend_verification_otp(user_id, "email")

        # Assert
        # Check new session created
        mock_session_repository.save.assert_called_once()
        saved_session = mock_session_repository.save.call_args[0][0]

        # Check if saved_session.id is session_id
        assert saved_session.id == session_id

        # Check OTP sent
        mock_otp_service.send_otp.assert_called_once()
        otp_request = mock_otp_service.send_otp.call_args[0][0]
        assert otp_request.session_id == session_id
        assert otp_request.user_id == user_id
