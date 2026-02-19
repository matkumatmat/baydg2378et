import asyncio
import time
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ResetPasswordRequestDTO
from app.application.utils.Cryptography import Salter
from app.domain.session.SessionDomain import SessionDomain, SessionStatus, SessionType
from app.domain.authentication.User import User
from datetime import datetime

# Setup
SALT = "test_salt_12345"
PASSWORD = "SecurePassword123!"
N = 20

async def benchmark():
    print("Initializing Benchmark for UserForgetPasswordService...")

    # Mocks
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    uow = AsyncMock()

    # Real Salter
    salter = Salter(SALT)

    service = UserForgetPasswordService(
        user_repository=user_repo,
        session_repository=session_repo,
        otp_service=otp_service,
        password_hasher=salter,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    # Prepare Data
    user_id = uuid4()
    session_id = uuid4()

    user = User(
        id=user_id, username="u", email="e", phone="p", region="r", company="c",
        password="old_pw", role="user", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
        actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
    )

    session = SessionDomain(
        id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
        session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
        user_id=user_id,
        payload={"verified": True}
    )

    # Mock returns
    session_repo.get_by_id.return_value = session
    user_repo.find_by_id.return_value = user

    request = ResetPasswordRequestDTO(
        session_id=session_id,
        new_password=PASSWORD,
        confirm_password=PASSWORD
    )

    print(f"--- Starting Concurrent Reset Password Test (n={N}) ---")
    start_time = time.time()

    tasks = []
    for _ in range(N):
        tasks.append(service.reset_password(request))

    await asyncio.gather(*tasks)

    end_time = time.time()
    total_time = end_time - start_time

    print(f"Concurrent execution took: {total_time:.4f} seconds")
    print(f"Average time per request: {total_time/N:.4f} seconds")

    # Simulate Blocking (Sequential)
    # Since we can't easily change the code to be blocking without patching,
    # we can just run sequential execution which is effectively what blocking code would do in an event loop
    # (if it blocked, it would be serialized).
    # Wait, if code is blocking, even concurrent tasks would be serialized.
    # So "Sequential" here effectively mimics "Blocking" performance roughly
    # (actually blocking would be slightly worse because it freezes loop).
    # But strictly speaking, `asyncio.to_thread` allows concurrency.

    # However, to show the benefit, we can compare with `N * single_hash_time`.

    print(f"\n--- Measuring Single Hash Time (Blocking) ---")
    start_time = time.time()
    salter.hash_password(PASSWORD)
    end_time = time.time()
    single_hash_time = end_time - start_time
    print(f"Single hash took: {single_hash_time:.4f} seconds")

    estimated_blocking_time = single_hash_time * N
    print(f"Estimated time if blocking (sequential): {estimated_blocking_time:.4f} seconds")

    speedup = estimated_blocking_time / total_time
    print(f"\nSpeedup Factor: {speedup:.2f}x")

if __name__ == "__main__":
    asyncio.run(benchmark())
