import pytest
from unittest.mock import MagicMock, AsyncMock
from uuid import uuid4
from datetime import datetime

from app.application.user.profile.UserProfileService import UserProfileService
from app.application.user.profile.ProfileDTO import ChangePasswordRequestDTO

@pytest.mark.asyncio
async def test_change_password_verify_offload():
    user_repo = AsyncMock()
    otp_service = AsyncMock()
    session_repo = AsyncMock()
    session_management = AsyncMock()
    password_hasher = MagicMock() # MUST be MagicMock for sync methods!
    uuid_gen = MagicMock()
    datetime_utils = MagicMock()
    uow = AsyncMock()

    # Needs to be an AsyncContextManager mock for uow
    uow.__aenter__.return_value = uow
    uow.__aexit__.return_value = None

    service = UserProfileService(
        user_repo, otp_service, session_repo, session_management,
        password_hasher, uuid_gen, datetime_utils, uow
    )

    user_id = uuid4()
    user_repo.find_by_id.return_value = MagicMock()
    user_repo.find_by_id.return_value.password = "old_hash"
    user_repo.find_by_id.return_value.is_active = True

    req = ChangePasswordRequestDTO(
        old_password="wrong_password",
        new_password="new_password",
        confirm_password="new_password"
    )

    password_hasher.verify_password.return_value = False

    with pytest.raises(ValueError, match="Current password is incorrect"):
        await service.change_password(user_id, req)

    password_hasher.verify_password.assert_called_once_with("wrong_password", "old_hash")
