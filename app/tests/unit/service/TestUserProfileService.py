import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

from app.application.user.profile.UserProfileService import UserProfileService
from app.application.user.profile.ProfileDTO import (
    ChangePasswordRequestDTO,
    DeleteAccountRequestDTO
)
from app.domain.authentication.User import User

class TestUserProfileService:
    @pytest.fixture
    def mock_deps(self):
        return {
            "user_repo": AsyncMock(),
            "otp_service": AsyncMock(),
            "session_repo": AsyncMock(),
            "session_management": AsyncMock(),
            "hasher": MagicMock(),
            "uuid_gen": MagicMock(),
            "dt_utils": MagicMock(),
            "uow": AsyncMock()
        }

    @pytest.fixture
    def service(self, mock_deps):
        mock_deps["dt_utils"].now_utc.return_value = datetime.now(timezone.utc)
        return UserProfileService(
            user_repository=mock_deps["user_repo"],
            otp_service=mock_deps["otp_service"],
            session_repository=mock_deps["session_repo"],
            session_management_service=mock_deps["session_management"],
            password_hasher=mock_deps["hasher"],
            uuid_generator=mock_deps["uuid_gen"],
            datetime_utils=mock_deps["dt_utils"],
            uow=mock_deps["uow"]
        )

    @pytest.mark.asyncio
    async def test_change_password_success(self, service, mock_deps):
        # Arrange
        user_id = uuid4()
        user = MagicMock(spec=User)
        user.id = user_id
        user.password = "old_hashed_password"
        user.is_active = True

        mock_deps["user_repo"].find_by_id.return_value = user
        mock_deps["hasher"].verify_password.return_value = True
        mock_deps["hasher"].hash_password.return_value = "new_hashed_password"

        request = ChangePasswordRequestDTO(
            old_password="OldPassword123!",
            new_password="NewPassword123!",
            confirm_new_password="NewPassword123!"
        )

        # Act
        response = await service.change_password(user_id, request)

        # Assert
        assert response.success is True
        mock_deps["hasher"].verify_password.assert_called_with("OldPassword123!", "old_hashed_password")
        mock_deps["hasher"].hash_password.assert_called_with("NewPassword123!")
        user.change_password.assert_called_with("new_hashed_password", mock_deps["dt_utils"].now_utc.return_value)
        mock_deps["user_repo"].update.assert_called_with(user)
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_change_password_invalid_old_password(self, service, mock_deps):
        # Arrange
        user_id = uuid4()
        user = MagicMock(spec=User)
        user.id = user_id
        user.password = "old_hashed_password"
        user.is_active = True

        mock_deps["user_repo"].find_by_id.return_value = user
        mock_deps["hasher"].verify_password.return_value = False

        request = ChangePasswordRequestDTO(
            old_password="WrongPassword123!",
            new_password="NewPassword123!",
            confirm_new_password="NewPassword123!"
        )

        # Act & Assert
        with pytest.raises(ValueError, match="Current password is incorrect"):
            await service.change_password(user_id, request)

    @pytest.mark.asyncio
    async def test_delete_account_success(self, service, mock_deps):
        # Arrange
        user_id = uuid4()
        user = MagicMock(spec=User)
        user.id = user_id
        user.password = "hashed_password"

        mock_deps["user_repo"].find_by_id.return_value = user
        mock_deps["hasher"].verify_password.return_value = True

        request = DeleteAccountRequestDTO(
            confirm_password="Password123!",
            reason="Goodbye"
        )

        # Act
        response = await service.delete_account(user_id, request)

        # Assert
        assert response.success is True
        mock_deps["hasher"].verify_password.assert_called_with("Password123!", "hashed_password")
        user.prepare_for_soft_delete.assert_called()
        mock_deps["user_repo"].update.assert_called_with(user)
        mock_deps["uow"].commit.assert_called()
