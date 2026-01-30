import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID
from datetime import datetime, timedelta, timezone

from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ForgetPasswordRequestDTO, VerifyForgetPasswordOtpDTO, ResetPasswordRequestDTO
from app.application.user.otp.OtpDTO import ValidateOtpRequestDTO, OtpValidationResultDTO
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType, OtpPurpose

# Mocks
class MockBackgroundTasks:
    def add_task(self, func, *args, **kwargs):
        pass

@pytest.mark.asyncio
async def test_initiate_forget_password_success():
    # Arrange
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    hasher = MagicMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    service = UserForgetPasswordService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    request = ForgetPasswordRequestDTO(
        email="test@example.com",
        device_fingerprint="fingerprint",
        ip_address="127.0.0.1"
    )

    mock_user = MagicMock()
    mock_user.id = uuid4()
    user_repo.find_by_email.return_value = mock_user

    session_id = uuid4()
    uuid_gen.generate.return_value = session_id

    now = datetime.now(timezone.utc)
    dt_utils.now_utc.return_value = now
    dt_utils.add_timedelta.side_effect = lambda dt, td: dt + td

    bg_tasks = MockBackgroundTasks()
    deps = MagicMock()

    # Act
    user_id, result_session_id = await service.initiate_forget_password(request, bg_tasks, deps)

    # Assert
    assert user_id == mock_user.id
    assert result_session_id == session_id

    user_repo.find_by_email.assert_called_once_with("test@example.com")
    session_repo.save.assert_called_once()

    # Check session details
    saved_session = session_repo.save.call_args[0][0]
    assert saved_session.user_id == mock_user.id
    assert saved_session.session_type == SessionType.REQUEST
    assert saved_session.payload["purpose"] == OtpPurpose.PASSWORD_RESET.value


@pytest.mark.asyncio
async def test_verify_otp_success():
    # Arrange
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    hasher = MagicMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    service = UserForgetPasswordService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    session_id = uuid4()
    request = VerifyForgetPasswordOtpDTO(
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
        payload={"verified": False}
    )
    session_repo.get_by_id.return_value = session_domain

    # Act
    await service.verify_otp(request)

    # Assert
    otp_service.validate_otp.assert_called_once()
    assert session_domain.payload["verified"] is True
    session_repo.save.assert_called_once_with(session_domain)


@pytest.mark.asyncio
async def test_reset_password_success():
    # Arrange
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    hasher = MagicMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    service = UserForgetPasswordService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    session_id = uuid4()
    request = ResetPasswordRequestDTO(
        session_id=session_id,
        new_password="new_secret_password",
        confirm_password="new_secret_password"
    )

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
        payload={"verified": True}
    )
    session_repo.get_by_id.return_value = session_domain

    mock_user = MagicMock()
    mock_user.id = user_id
    user_repo.find_by_id.return_value = mock_user

    hasher.hash_password.return_value = "hashed_new_password"

    # Act
    # We use patch to verify asyncio.to_thread is called if possible, or just rely on behaviour
    with patch("asyncio.to_thread", new_callable=AsyncMock) as mock_to_thread:
        mock_to_thread.return_value = "hashed_new_password"
        await service.reset_password(request)

        # Assert
        # Verify asyncio.to_thread was called with hasher.hash_password
        mock_to_thread.assert_called_once()
        args, _ = mock_to_thread.call_args
        assert args[0] == hasher.hash_password
        assert args[1] == "new_secret_password"

    # Verify user password updated
    mock_user.update_password.assert_called_once_with("hashed_new_password")

    # Verify session revoked
    assert session_domain.status == SessionStatus.REVOKED
    session_repo.save.assert_called_once_with(session_domain)

    # Verify user saved/updated
    # AsyncMock has all attributes, so it has 'update'.
    user_repo.update.assert_called_once_with(mock_user)
