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
from pydantic import SecretStr

class TestUserProfileService:
    @pytest.fixture
    def mock_deps(self):
        return {
            "user_repo": AsyncMock(),
            "otp_service": AsyncMock(),
            "session_repo": AsyncMock(),
            "session_mgmt": AsyncMock(),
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
            session_management_service=mock_deps["session_mgmt"],
            password_hasher=mock_deps["hasher"],
            uuid_generator=mock_deps["uuid_gen"],
            datetime_utils=mock_deps["dt_utils"],
            uow=mock_deps["uow"]
        )

    @pytest.mark.asyncio
    async def test_change_password_success(self, service, mock_deps):
        """
        Tests that change_password succeeds with sync hasher when properly wrapped in asyncio.to_thread
        """
        user_id = uuid4()
        user = User(
            id=user_id, username="u", email="e", phone="p", region="r", company="c",
            password="hashed_old_password", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False,
            role="user"
        )
        mock_deps["user_repo"].find_by_id.return_value = user

        # Configure hasher to be synchronous (standard behavior of Salter)
        mock_deps["hasher"].verify_password.return_value = True
        mock_deps["hasher"].hash_password.return_value = "new_hashed_password"

        request = ChangePasswordRequestDTO(
            old_password=SecretStr("old_password"),
            new_password=SecretStr("new_password"),
            confirm_password=SecretStr("new_password")
        )

        response = await service.change_password(user_id, request)

        assert response.success is True
        mock_deps["hasher"].verify_password.assert_called()
        mock_deps["hasher"].hash_password.assert_called()
        mock_deps["uow"].commit.assert_called()

    @pytest.mark.asyncio
    async def test_delete_account_success(self, service, mock_deps):
        user_id = uuid4()
        user = User(
            id=user_id, username="u", email="e", phone="p", region="r", company="c",
            password="hashed_password", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False,
            role="user"
        )
        mock_deps["user_repo"].find_by_id.return_value = user
        mock_deps["hasher"].verify_password.return_value = True

        request = DeleteAccountRequestDTO(
            password=SecretStr("password"),
            confirm_password=SecretStr("password"),
            reason="reason"
        )

        response = await service.delete_account(user_id, request)

        assert response.success is True
        mock_deps["hasher"].verify_password.assert_called()
        mock_deps["uow"].commit.assert_called()
