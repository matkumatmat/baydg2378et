import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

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
    def add_task(self, func, *args, **kwargs):
        pass

@pytest.mark.asyncio
class TestUserForgetPasswordFlow:
    async def test_full_flow_success(self, mock_datetime_utils, mock_uuid_generator, mock_salter):
        # Setup Mocks
        user_repo = AsyncMock()
        session_repo = AsyncMock()
        otp_service = AsyncMock()
        uow = AsyncMock()

        # User exists
        user_id = uuid4()
        user = User(
            id=user_id, username="u", email="test@example.com", phone="123", region="r", company="c",
            password="old_password", role="USER", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
        )
        user_repo.find_by_email.return_value = user
        user_repo.find_by_id.return_value = user

        # Session behavior
        session_storage = {}
        async def save_session(session):
            session_storage[session.id] = session
        async def get_session(sid):
            return session_storage.get(sid)

        session_repo.save.side_effect = save_session
        session_repo.get_by_id.side_effect = get_session

        # OTP behavior
        otp_service.validate_otp.return_value = OtpValidationResultDTO(is_valid=True, session_id=uuid4())

        # Instantiate Service
        service = UserForgetPasswordService(
            user_repository=user_repo,
            session_repository=session_repo,
            otp_service=otp_service,
            password_hasher=mock_salter,
            uuid_generator=mock_uuid_generator,
            datetime_utils=mock_datetime_utils,
            uow=uow
        )

        bg_tasks = MockBackgroundTasks()
        deps = MagicMock()

        # 1. Initiate
        req_init = ForgetPasswordRequestDTO(email="test@example.com")
        uid, sid = await service.initiate_forget_password(req_init, bg_tasks, deps)

        assert uid == user_id
        assert sid in session_storage
        assert session_storage[sid].status == SessionStatus.ACTIVE

        # 2. Verify OTP
        req_verify = VerifyForgetPasswordOtpDTO(session_id=sid, otp_code="123456")
        otp_service.validate_otp.return_value = OtpValidationResultDTO(is_valid=True, session_id=sid)

        await service.verify_otp(req_verify)

        assert session_storage[sid].payload["verified"] is True

        # 3. Reset Password
        req_reset = ResetPasswordRequestDTO(
            session_id=sid,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )

        await service.reset_password(req_reset)

        # Verify Password Changed
        # mock_salter fixture returns "hashed_password_123"
        assert user.password == "hashed_password_123"
        assert session_storage[sid].status == SessionStatus.REVOKED
