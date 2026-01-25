import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from app.application.user.login.UserLoginService import UserLoginService
from app.application.user.login.LoginDTO import LoginRequestDTO, ValidateLoginOtpDTO
from app.domain.authentication.User import User
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionType, SessionStatus, OtpPurpose
from app.application.user.otp.OtpDTO import OtpResponseDTO, OtpValidationResultDTO

@pytest.fixture
def mock_user_repo():
    return AsyncMock()

@pytest.fixture
def mock_session_repo():
    return AsyncMock()

@pytest.fixture
def mock_otp_service():
    return AsyncMock()

@pytest.fixture
def mock_token_service():
    service = MagicMock()
    service.generate_access_token.return_value = "access_token"
    service.generate_refresh_token.return_value = "refresh_token"
    return service

@pytest.fixture
def mock_hasher():
    hasher = MagicMock()
    hasher.verify_password.return_value = True
    return hasher

@pytest.fixture
def mock_uuid_gen():
    gen = MagicMock()
    gen.generate.return_value = uuid4()
    return gen

@pytest.fixture
def mock_datetime():
    dt = MagicMock()
    dt.now_utc.return_value = datetime.now(timezone.utc)
    dt.add_timedelta.side_effect = lambda d, t: d + t
    return dt

@pytest.fixture
def mock_uow():
    return AsyncMock()

@pytest.fixture
def login_service(
    mock_user_repo,
    mock_session_repo,
    mock_otp_service,
    mock_token_service,
    mock_hasher,
    mock_uuid_gen,
    mock_datetime,
    mock_uow
):
    return UserLoginService(
        user_repository=mock_user_repo,
        session_repository=mock_session_repo,
        otp_service=mock_otp_service,
        token_service=mock_token_service,
        password_hasher=mock_hasher,
        uuid_generator=mock_uuid_gen,
        datetime_utils=mock_datetime,
        uow=mock_uow
    )

@pytest.mark.asyncio
async def test_initiate_login_success(login_service, mock_user_repo, mock_otp_service, mock_datetime):
    user_id = uuid4()
    mock_user_repo.find_by_email.return_value = User(
        id=user_id,
        username="test",
        email="test@example.com",
        phone=None,
        region=None,
        company=None,
        password="hashed_password",
        is_active=True,
        actived_at=None,
        inactived_at=None,
        is_verified=True,
        verified_at=None,
        created_at=mock_datetime.now_utc(),
        updated_at=mock_datetime.now_utc(),
        deleted=False
    )

    mock_otp_service.send_otp.return_value = OtpResponseDTO(
        session_id=uuid4(),
        provider_type="email",
        expires_at=mock_datetime.now_utc() + timedelta(minutes=10),
        retry_count=0,
        max_retry_allowed=3
    )

    request = LoginRequestDTO(email="test@example.com", password="password")
    response = await login_service.initiate_login(request)

    assert response.message == "OTP sent to test@example.com"
    assert response.next_step == "verify_otp"
    mock_user_repo.find_by_email.assert_called_once()
    mock_otp_service.send_otp.assert_called_once()

@pytest.mark.asyncio
async def test_verify_login_success(login_service, mock_session_repo, mock_otp_service, mock_token_service):
    session_id = uuid4()
    user_id = uuid4()

    mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(
        is_valid=True,
        session_id=session_id
    )

    mock_session_repo.get_by_id.return_value = SessionDomain(
        id=session_id,
        created_at=datetime.now(timezone.utc),
        expired_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        session_type=SessionType.REQUEST,
        status=SessionStatus.ACTIVE,
        user_id=user_id,
        identifier="fingerprint"
    )

    request = ValidateLoginOtpDTO(session_id=session_id, otp_code="123456")
    response = await login_service.verify_login(request)

    assert response.access_token == "access_token"
    assert response.refresh_token == "refresh_token"
    assert response.next_step == "authenticated"
    mock_token_service.generate_access_token.assert_called_once()
    mock_session_repo.save.assert_called_once()
