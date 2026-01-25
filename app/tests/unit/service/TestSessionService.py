import pytest
from unittest.mock import AsyncMock, Mock
from uuid import uuid4, UUID
from datetime import datetime, timezone, timedelta

from app.application.user.session.SessionService import SessionService
from app.application.user.session.SessionDTO import (
    CreateOtpSessionRequestDTO,
    SessionResponseDTO
)
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import (
    SessionType,
    SessionStatus,
    OtpDeliveryMethod,
    OtpPurpose,
    AuthProviderType  # Add this import
)
from app.domain.authentication.Otp import OtpCode
from app.domain.authorization.Session import Session as AuthSession
from app.application.user.AuthenticationDTO import AuthenticationResponseDTO

class TestSessionService:
    @pytest.fixture
    def mock_session_repo(self):
        return AsyncMock()

    @pytest.fixture
    def mock_otp_factory(self):
        mock = Mock()
        
        # Mock OTP creation
        test_otp = OtpCode(
            id=uuid4(),
            user_id=None,
            original_code="123456",
            code_hash="hashed_123456",
            delivery_target="test@example.com",
            delivery_method=OtpDeliveryMethod.EMAIL,
            purpose=OtpPurpose.VERIFICATION,
            expired_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            is_used=False,
            used_at=None
        )
        
        mock.create.return_value = (test_otp, "123456")
        return mock

    @pytest.fixture
    def mock_session_factory(self):
        mock = Mock()
        
        # Mock session creation
        test_session = AuthSession(
            id=uuid4(),
            user_id=uuid4(),
            refresh_token_hash="hashed_refresh_token",
            device_info="device123",
            ip_address="192.168.1.1",
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            revoked_at=None,
            created_at=datetime.now(timezone.utc)
        )
        
        test_auth_response = AuthenticationResponseDTO(
            user_id=uuid4(),
            session_id=uuid4(),
            access_token="access_token_123",
            refresh_token="refresh_token_456",
            expires_in=3600,
            token_type="Bearer"
        )
        
        mock.create.return_value = (test_session, test_auth_response)
        return mock

    @pytest.fixture
    def mock_datetime_utils(self):
        mock = Mock()
        mock.now_utc.return_value = datetime.now(timezone.utc)
        return mock

    @pytest.fixture
    def session_service(self, mock_session_repo, mock_otp_factory, mock_session_factory, mock_datetime_utils):
        return SessionService(
            session_repo=mock_session_repo,
            otp_factory=mock_otp_factory,
            session_factory=mock_session_factory,
            datetime_utils=mock_datetime_utils
        )

    @pytest.mark.asyncio
    async def test_initiate_otp_success(self, session_service, mock_session_repo, mock_otp_factory):
        """Test successful OTP session initiation"""
        # Arrange
        request = CreateOtpSessionRequestDTO(
            device_fingerprint="device123",
            ip_address="192.168.1.1",
            provider_target=AuthProviderType.EMAIL,  # Use enum value
            provider_value="test@example.com",
            purpose=SessionType.AUTHENTICATED,  # Use SessionType enum
            user_id=None
        )
        
        # Act
        result = await session_service.initiate_otp(request)
        
        # Assert
        assert isinstance(result, SessionResponseDTO)
        assert result.session_id is not None
        assert result.is_authenticated is False  # User not authenticated yet
        
        # Verify session was saved
        mock_session_repo.save.assert_called_once()
        saved_session = mock_session_repo.save.call_args[0][0]
        assert isinstance(saved_session, SessionDomain)
        assert saved_session.session_type == SessionType.OTP_VERIFICATION

    @pytest.mark.asyncio
    async def test_create_authenticated_session_success(self, session_service, mock_session_repo, mock_session_factory):
        """Test successful authenticated session creation"""
        # Arrange
        user_id = uuid4()
        device_info = "device123"
        ip_address = "192.168.1.1"
        
        # Mock session factory dengan UUID yang sesuai
        test_user_id = user_id  # Use the same user_id
        test_session_id = uuid4()
        
        test_auth_response = AuthenticationResponseDTO(
            user_id=test_user_id,  # Gunakan user_id yang sama
            session_id=test_session_id,
            access_token="access_token_123",
            refresh_token="refresh_token_456",
            expires_in=3600,
            token_type="Bearer"
        )
        
        test_session = AuthSession(
            id=test_session_id,
            user_id=test_user_id,
            refresh_token_hash="hashed_refresh_token",
            device_info=device_info,
            ip_address=ip_address,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            revoked_at=None,
            created_at=datetime.now(timezone.utc)
        )
        
        mock_session_factory.create.return_value = (test_session, test_auth_response)
        
        # Act
        result = await session_service.create_authenticated_session(
            user_id=user_id,
            device_info=device_info,
            ip_address=ip_address
        )
        
        # Assert
        assert isinstance(result, AuthenticationResponseDTO)
        assert result.user_id == user_id  # Sekarang harus match
        assert result.access_token is not None
        
        # Verify session was saved
        mock_session_repo.save.assert_called_once()
        saved_session = mock_session_repo.save.call_args[0][0]
        assert isinstance(saved_session, SessionDomain)
        assert saved_session.session_type == SessionType.AUTHENTICATED
        assert saved_session.user_id == user_id