import asyncio
import time
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock

from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ResetPasswordRequestDTO
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType
from app.domain.authentication.User import User

# Simulated latency for password hashing (e.g., 50ms)
HASH_LATENCY = 0.05

class MockSalter:
    def hash_password(self, password: str) -> str:
        # Simulate CPU blocking work
        time.sleep(HASH_LATENCY)
        return "hashed_password"

    def verify_password(self, password: str, hashed_password: str) -> bool:
        time.sleep(HASH_LATENCY)
        return True

async def run_benchmark():
    # Setup Mocks
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    otp_service = AsyncMock()
    hasher = MockSalter()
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

    CONCURRENT_REQUESTS = 50

    user_id = uuid4()
    user = User(
        id=user_id, username="u", email="test@test.com", phone="123", region="r", company="c",
        password="pw", role="user", is_active=True, created_at=datetime.now(), updated_at=datetime.now(),
        actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
    )
    user_repo.find_by_id.return_value = user

    # Global Side Effect: Always return a NEW active session for any ID
    def get_session_side_effect(sid):
        return SessionDomain(
            id=sid, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            user_id=user_id,
            payload={"verified": True}
        )
    session_repo.get_by_id.side_effect = get_session_side_effect

    tasks = []
    print(f"Benchmarking with {CONCURRENT_REQUESTS} concurrent requests...")
    print(f"Simulated Hashing Latency: {HASH_LATENCY}s")

    start_time = time.perf_counter()

    for _ in range(CONCURRENT_REQUESTS):
        session_id = uuid4()
        request = ResetPasswordRequestDTO(
            session_id=session_id,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )
        tasks.append(service.reset_password(request))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    total_time = end_time - start_time

    print(f"Total Time: {total_time:.4f} seconds")
    print(f"Avg Time per Request: {total_time / CONCURRENT_REQUESTS:.4f} seconds")
    print("-" * 30)

if __name__ == "__main__":
    asyncio.run(run_benchmark())
