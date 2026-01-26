import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4, UUID
from datetime import datetime, timedelta, timezone

from app.application.user.login.UserLoginService import UserLoginService
from app.application.user.login.LoginDTO import LoginRequestDTO, LoginResponseDTO, ValidateLoginOtpDTO
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, OtpResponseDTO, ValidateOtpRequestDTO, OtpValidationResultDTO
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType, OtpPurpose

# Mocks
class MockBackgroundTasks:
    def add_task(self, func, *args, **kwargs):
        pass

@pytest.mark.asyncio
async def test_initiate_login_success():
    # Arrange
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    token_service = AsyncMock()
    hasher = MagicMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    service = UserLoginService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        token_service=token_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    request = LoginRequestDTO(
        email="test@example.com",
        password="password",
        device_fingerprint="fingerprint",
        ip_address="127.0.0.1"
    )

    mock_user = MagicMock()
    mock_user.id = uuid4()
    mock_user.password = "hashed_password"
    user_repo.find_by_email.return_value = mock_user

    # Mock verify password to return True
    hasher.verify_password.return_value = True

    session_id = uuid4()
    uuid_gen.generate.return_value = session_id

    now = datetime.now(timezone.utc)
    dt_utils.now_utc.return_value = now
    dt_utils.add_timedelta.side_effect = lambda dt, td: dt + td

    bg_tasks = MockBackgroundTasks()

    # Act
    response = await service.initiate_login(request, bg_tasks)

    # Assert
    assert isinstance(response, LoginResponseDTO)
    assert response.session_id == session_id
    assert response.next_step == "verify_otp"

    # Verify OTP service was NOT awaited but added to background tasks
    # (In a real mock, we'd verify bg_tasks.add_task was called, but here we just check execution flow)
    otp_service.send_otp.assert_not_called() # Should not be called directly

    user_repo.find_by_email.assert_called_once_with("test@example.com")
    session_repo.save.assert_called_once()


@pytest.mark.asyncio
async def test_verify_login_success():
    # Arrange
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    token_service = AsyncMock()
    hasher = MagicMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    service = UserLoginService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        token_service=token_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    session_id = uuid4()
    request = ValidateLoginOtpDTO(
        session_id=session_id,
        otp_code="123456",
        device_fingerprint="fp"
    )

    otp_validation_result = OtpValidationResultDTO(
        is_valid=True,
        session_id=session_id
    )
    otp_service.validate_otp.return_value = otp_validation_result

    user_id = uuid4()
    session_domain = SessionDomain(
        id=session_id,
        user_id=user_id,
        created_at=datetime.now(timezone.utc),
        expired_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        session_type=SessionType.REQUEST,
        status=SessionStatus.ACTIVE,
        identifier="fp",
        ip_address="127.0.0.1",
        payload={}
    )
    session_repo.get_by_id.return_value = session_domain

    # Fix: Make token generation synchronous mocks if needed,
    # but based on error, `TokenService.generate_*` might be async or returning coroutines in the mock?
    # The `TokenService` code I read earlier was synchronous.
    # However, `AsyncMock` by default makes everything async. `token_service` is an `AsyncMock`.
    # We should use `MagicMock` if the service methods are synchronous, or configure AsyncMock correctly.
    # TokenService methods are sync in the implementation I saw.
    token_service = MagicMock()
    token_service.generate_access_token.return_value = "access_token"
    token_service.generate_refresh_token.return_value = "refresh_token"

    # Re-init service with new token_service
    service = UserLoginService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        token_service=token_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    dt_utils.now_utc.return_value = datetime.now(timezone.utc)
    dt_utils.add_timedelta.side_effect = lambda dt, td: dt + td

    # Act
    response = await service.verify_login(request)

    # Assert
    assert isinstance(response, LoginResponseDTO)
    assert response.access_token == "access_token"
    assert response.next_step == "authenticated"

    otp_service.validate_otp.assert_called_once()
    session_repo.save.assert_called_once()
    assert session_domain.status == SessionStatus.ACTIVE
    assert session_domain.session_type == SessionType.AUTHENTICATED
