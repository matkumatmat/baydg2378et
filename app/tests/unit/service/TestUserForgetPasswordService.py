import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, UTC
from typing import Any

from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import (
    ForgetPasswordRequestDTO,
    VerifyForgetPasswordOtpDTO,
    ResetPasswordRequestDTO
)
from app.application.user.otp.OtpDTO import OtpValidationResultDTO
from app.domain.authentication.User import User
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType

class MockBackgroundTasks:
    def add_task(self, func: Any, *args: Any, **kwargs: Any) -> None:
        pass

class TestUserForgetPasswordService:
    @pytest.fixture
    def mock_deps(self) -> dict[str, Any]:
        return {
            "user_repo": AsyncMock(),
            "session_repo": AsyncMock(),
            "otp_service": AsyncMock(),
            "hasher": MagicMock(),
            "uuid_gen": MagicMock(),
            "dt_utils": MagicMock(),
            "uow": AsyncMock()
        }

    @pytest.fixture
    def service(self, mock_deps: dict[str, Any]) -> UserForgetPasswordService:
        mock_deps["dt_utils"].now_utc.return_value = datetime.now(UTC)
        mock_deps["dt_utils"].add_timedelta.side_effect = lambda dt, td: dt + td
        mock_deps["uuid_gen"].generate.return_value = uuid4()

        return UserForgetPasswordService(
            user_repository=mock_deps["user_repo"],
            session_repository=mock_deps["session_repo"],
            otp_service=mock_deps["otp_service"],
            password_hasher=mock_deps["hasher"],
            uuid_generator=mock_deps["uuid_gen"],
            datetime_utils=mock_deps["dt_utils"],
            uow=mock_deps["uow"]
        )

    @pytest.mark.asyncio
    async def test_initiate_forget_password_success(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        user = User(
            id=uuid4(), username="u", email="test@test.com", phone="123", region="r", company="c",
            password="pw", role="user", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
        )
        mock_deps["user_repo"].find_by_email.return_value = user

        request = ForgetPasswordRequestDTO(email="test@test.com")
        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()

        # Act
        user_id, _ = await service.initiate_forget_password(request, bg_tasks, deps) # type: ignore

        # Assert
        assert user_id == user.id
        mock_deps["session_repo"].save.assert_called_once()
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_initiate_forget_password_with_phone_success(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        user = User(
            id=uuid4(), username="u", email="test@test.com", phone="1234567890", region="r", company="c",
            password="pw", role="user", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
        )
        mock_deps["user_repo"].find_by_email.return_value = None
        mock_deps["user_repo"].find_by_phone.return_value = user

        request = ForgetPasswordRequestDTO(phone="1234567890")
        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()

        # Act
        user_id, _ = await service.initiate_forget_password(request, bg_tasks, deps) # type: ignore

        # Assert
        assert user_id == user.id
        mock_deps["user_repo"].find_by_phone.assert_called_with("1234567890")
        mock_deps["session_repo"].save.assert_called_once()

    @pytest.mark.asyncio
    async def test_initiate_forget_password_user_not_found(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        mock_deps["user_repo"].find_by_email.return_value = None
        mock_deps["user_repo"].find_by_phone.return_value = None
        request = ForgetPasswordRequestDTO(email="unknown@test.com")
        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()

        # Act & Assert
        with pytest.raises(ValueError, match="User not found"):
            await service.initiate_forget_password(request, bg_tasks, deps) # type: ignore

    @pytest.mark.asyncio
    async def test_verify_otp_success(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        session_id = uuid4()
        session = SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            payload={"verified": False}
        )
        mock_deps["otp_service"].validate_otp.return_value = OtpValidationResultDTO(
            is_valid=True, session_id=session_id
        )
        mock_deps["session_repo"].get_by_id.return_value = session

        request = VerifyForgetPasswordOtpDTO(session_id=session_id, otp_code="123456")

        # Act
        await service.verify_otp(request)

        # Assert
        if session.payload:
            assert session.payload["verified"] is True
        mock_deps["session_repo"].save.assert_called_with(session)
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_verify_otp_invalid(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        mock_deps["otp_service"].validate_otp.return_value = OtpValidationResultDTO(
            is_valid=False, error_message="Invalid OTP", session_id=uuid4()
        )
        request = VerifyForgetPasswordOtpDTO(session_id=uuid4(), otp_code="123456")

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid OTP"):
            await service.verify_otp(request)

    @pytest.mark.asyncio
    async def test_verify_otp_session_not_found(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        mock_deps["otp_service"].validate_otp.return_value = OtpValidationResultDTO(
            is_valid=True, session_id=uuid4()
        )
        mock_deps["session_repo"].get_by_id.return_value = None
        request = VerifyForgetPasswordOtpDTO(session_id=uuid4(), otp_code="123456")

        # Act & Assert
        with pytest.raises(ValueError, match="Session not found"):
            await service.verify_otp(request)

    @pytest.mark.asyncio
    async def test_reset_password_success(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        session_id = uuid4()
        user_id = uuid4()
        session = SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            user_id=user_id,
            payload={"verified": True}
        )

        mock_user = MagicMock(spec=User)
        mock_user.id = user_id

        mock_deps["session_repo"].get_by_id.return_value = session
        mock_deps["user_repo"].find_by_id.return_value = mock_user
        mock_deps["hasher"].hash_password.return_value = "new_hashed_password"

        request = ResetPasswordRequestDTO(
            session_id=session_id,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )

        # Act
        await service.reset_password(request)

        # Assert
        mock_deps["hasher"].hash_password.assert_called()
        mock_user.update_password.assert_called_with("new_hashed_password")
        assert session.status == SessionStatus.REVOKED
        mock_deps["session_repo"].save.assert_called_with(session)
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_reset_password_unverified(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        session_id = uuid4()
        session = SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            payload={"verified": False}
        )
        mock_deps["session_repo"].get_by_id.return_value = session
        request = ResetPasswordRequestDTO(
            session_id=session_id,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )

        # Act & Assert
        with pytest.raises(ValueError, match="OTP verification required"):
            await service.reset_password(request)

    @pytest.mark.asyncio
    async def test_reset_password_session_not_active(self, service: UserForgetPasswordService, mock_deps: dict[str, Any]) -> None:
        # Arrange
        session_id = uuid4()
        session = SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.REVOKED, # REVOKED
            payload={"verified": True}
        )
        mock_deps["session_repo"].get_by_id.return_value = session
        request = ResetPasswordRequestDTO(
            session_id=session_id,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )

        # Act & Assert
        with pytest.raises(ValueError, match="Session is not active"):
            await service.reset_password(request)
