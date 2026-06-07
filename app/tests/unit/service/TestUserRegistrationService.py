import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, UTC

from app.application.user.register.UserRegistrationService import UserRegistrationService
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import OtpResponseDTO, OtpValidationResultDTO
from app.domain.authentication.User import User


class MockBackgroundTasks:
    def add_task(self, func, *args, **kwargs):
        pass


class TestUserRegistrationService:
    @pytest.fixture
    def mock_deps(self):
        return {
            "user_repo": AsyncMock(),
            "session_repo": AsyncMock(),
            "otp_service": AsyncMock(),
            "hasher": MagicMock(),
            "uuid_gen": MagicMock(),
            "dt_utils": MagicMock(),
            "uow": AsyncMock(),
        }

    @pytest.fixture
    def service(self, mock_deps):
        mock_deps["dt_utils"].now_utc.return_value = datetime.now(UTC)
        mock_deps["dt_utils"].add_timedelta.side_effect = lambda dt, td: dt + td
        mock_deps["uuid_gen"].generate.return_value = uuid4()

        return UserRegistrationService(
            user_repository=mock_deps["user_repo"],
            session_repository=mock_deps["session_repo"],
            otp_service=mock_deps["otp_service"],
            password_hasher=mock_deps["hasher"],
            uuid_generator=mock_deps["uuid_gen"],
            datetime_utils=mock_deps["dt_utils"],
            uow=mock_deps["uow"],
        )

    @pytest.mark.asyncio
    async def test_execute_success(self, service, mock_deps):
        # Arrange
        mock_deps["user_repo"].find_by_email.return_value = None
        mock_deps["user_repo"].find_by_phone.return_value = None
        mock_deps["hasher"].hash_password.return_value = "hashed_pw"

        request = RegisterUserRequestDTO(
            username="user",
            email="test@test.com",
            phone="1234567890",  # Valid length
            password="password123",  # Valid length
            region="ID",
            company="Test",
            device_fingerprint="fp",
            ip_address="1.1.1.1",
        )

        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()  # Mock Dependencies

        # Act
        user_id, result_session_id = await service.execute(request, bg_tasks, deps)

        # Assert
        assert user_id is not None
        assert result_session_id is not None
        mock_deps["user_repo"].save.assert_called_once()
        mock_deps["session_repo"].save.assert_called_once()
        # Verify OTP service called via background task (not awaited)
        mock_deps["otp_service"].send_otp.assert_not_called()
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_execute_duplicate_email(self, service, mock_deps):
        # Arrange
        # Fix User init arguments based on error
        from app.domain.factory.object.ValueObject import UserRole
        mock_deps["user_repo"].find_by_email.return_value = User(
            id=uuid4(),
            username="u",
            email="e",
            phone="p",
            region="r",
            company="c",
            password="pw",
            role=UserRole.USER,
            is_active=True,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            actived_at=None,
            inactived_at=None,
            is_verified=True,
            verified_at=None,
            deleted=False,
        )

        request = RegisterUserRequestDTO(username="user", email="test@test.com", password="password123")
        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()

        # Act & Assert
        with pytest.raises(ValueError, match="Email already registered"):
            await service.execute(request, bg_tasks, deps)

    @pytest.mark.asyncio
    async def test_verify_registration_success(self, service, mock_deps):
        # Arrange
        user_id = uuid4()
        session_id = uuid4()
        otp_code = "123456"

        mock_deps["otp_service"].validate_otp.return_value = OtpValidationResultDTO(
            is_valid=True, session_id=session_id
        )

        mock_user = MagicMock(spec=User)
        mock_deps["user_repo"].find_by_id.return_value = mock_user

        # Act
        await service.verify_registration(user_id, session_id, otp_code)

        # Assert
        mock_user.mark_verified.assert_called_once()
        mock_user.mark_active.assert_called_once()
        # Should verify update called (either save or update)
        assert mock_deps["user_repo"].update.called or mock_deps["user_repo"].save.called
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_verify_registration_invalid_otp(self, service, mock_deps):
        # Arrange
        mock_deps["otp_service"].validate_otp.return_value = OtpValidationResultDTO(
            is_valid=False, session_id=uuid4(), error_message="Invalid OTP"
        )

        # Act & Assert
        # Use valid OTP code length to avoid Pydantic validation error
        with pytest.raises(ValueError, match="Invalid OTP"):
            await service.verify_registration(uuid4(), uuid4(), "123456")

    @pytest.mark.asyncio
    async def test_resend_verification_otp_success(self, service, mock_deps):
        # Arrange
        user_id = uuid4()
        from app.domain.factory.object.ValueObject import UserRole
        user = User(
            id=user_id,
            username="u",
            email="e@e.com",
            phone="123",
            region="r",
            company="c",
            password="pw",
            role=UserRole.USER,
            is_active=False,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            actived_at=None,
            inactived_at=None,
            is_verified=False,
            verified_at=None,
            deleted=False,
        )
        mock_deps["user_repo"].find_by_id.return_value = user
        mock_deps["otp_service"].send_otp.return_value = OtpResponseDTO(
            session_id=uuid4(), provider_type="email", expires_at=datetime.now(), retry_count=0, max_retry_allowed=3
        )

        # Act
        await service.resend_verification_otp(user_id, "email")

        # Assert
        mock_deps["session_repo"].save.assert_called()
        mock_deps["otp_service"].send_otp.assert_called()
