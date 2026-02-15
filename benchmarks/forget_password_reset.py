import asyncio
import time
import sys
import os
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

# Add project root to sys.path
sys.path.append(os.getcwd())

from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ResetPasswordRequestDTO
from app.application.utils.Cryptography import Salter
from app.domain.authentication.User import User
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType

SALT = "test_salt_very_secure_123"

async def benchmark_reset_password():
    # Setup Mocks
    mock_user_repo = AsyncMock()
    mock_session_repo = AsyncMock()
    mock_otp_service = AsyncMock()
    mock_uuid_gen = MagicMock()
    mock_dt_utils = MagicMock()
    mock_uow = AsyncMock()

    # Real Salter for CPU load
    real_hasher = Salter(SALT)

    service = UserForgetPasswordService(
        user_repository=mock_user_repo,
        session_repository=mock_session_repo,
        otp_service=mock_otp_service,
        password_hasher=real_hasher,
        uuid_generator=mock_uuid_gen,
        datetime_utils=mock_dt_utils,
        uow=mock_uow
    )

    # Prepare Data
    user_id = uuid4()
    session_id = uuid4()

    user = User(
        id=user_id, username="u", email="test@test.com", phone="123", region="r", company="c",
        password="old_password", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
        actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False,
        role="user"
    )

    def get_session(*args, **kwargs):
        return SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            user_id=user_id,
            payload={"verified": True}
        )

    mock_session_repo.get_by_id.side_effect = get_session
    mock_user_repo.find_by_id.return_value = user

    request = ResetPasswordRequestDTO(
        session_id=session_id,
        new_password="NewSecurePassword123!",
        confirm_password="NewSecurePassword123!"
    )

    n_requests = 50
    print(f"\n--- Starting Reset Password Benchmark (n={n_requests}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n_requests):
        # We need to create fresh mocks/returns if the service modifies them statefully in a way that breaks subsequent calls
        # But here it just updates password and saves. The mocks will just record calls.
        # However, `user` object is shared. That's fine for benchmark.
        tasks.append(service.reset_password(request))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Total time for {n_requests} requests: {duration:.4f} seconds")
    print(f"Average time per request: {duration/n_requests:.4f} seconds")
    return duration

if __name__ == "__main__":
    asyncio.run(benchmark_reset_password())
