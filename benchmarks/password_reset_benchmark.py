import asyncio
import time
import structlog
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ResetPasswordRequestDTO
from app.application.utils.Cryptography import Salter
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType
from app.domain.authentication.User import User
from datetime import datetime, timezone
from typing import Any

# Configure structlog to be less verbose
structlog.configure(
    processors=[structlog.processors.JSONRenderer()],
    logger_factory=structlog.PrintLoggerFactory(),
)

async def run_benchmark() -> None:
    # Setup Mocks
    mock_user_repo = AsyncMock()
    mock_session_repo = AsyncMock()
    mock_otp_service = AsyncMock()
    mock_uuid_gen = MagicMock()
    mock_dt_utils = MagicMock()
    mock_uow = AsyncMock()

    # Real Salter for CPU load
    real_salter = Salter("some_salt")

    # Setup Service
    service = UserForgetPasswordService(
        user_repository=mock_user_repo,
        session_repository=mock_session_repo,
        otp_service=mock_otp_service,
        password_hasher=real_salter,
        uuid_generator=mock_uuid_gen,
        datetime_utils=mock_dt_utils,
        uow=mock_uow
    )

    # Setup Data
    user_id = uuid4()
    session_id = uuid4()

    def create_fresh_session(*args: Any, **kwargs: Any) -> SessionDomain:
        return SessionDomain(
            id=session_id,
            created_at=datetime.now(timezone.utc),
            expired_at=datetime.now(timezone.utc),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            user_id=user_id,
            payload={"verified": True}
        )

    user = User(
        id=user_id, username="u", email="e", phone="p", region="r", company="c",
        password="old", role="user", is_active=True,
        created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc),
        actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
    )

    mock_session_repo.get_by_id.side_effect = create_fresh_session
    mock_user_repo.find_by_id.return_value = user

    request = ResetPasswordRequestDTO(
        session_id=session_id,
        new_password="NewPassword123!",
        confirm_password="NewPassword123!"
    )

    concurrent_requests = 20

    print(f"Running benchmark with {concurrent_requests} concurrent requests...")

    # --- Scenario 1: Optimized (Current) ---
    start_time = time.perf_counter()
    tasks = [service.reset_password(request) for _ in range(concurrent_requests)]
    await asyncio.gather(*tasks)
    end_time = time.perf_counter()
    optimized_duration = end_time - start_time
    print(f"Optimized (Async/Threaded) Duration: {optimized_duration:.4f}s")

    # --- Scenario 2: Unoptimized (Blocking) ---
    # Monkeypatch asyncio.to_thread to be blocking
    original_to_thread = asyncio.to_thread

    async def blocking_to_thread(func: Any, *args: Any, **kwargs: Any) -> Any:
        # Run directly in the event loop (blocking it)
        return func(*args, **kwargs)

    # We assign to Any to avoid mypy complaining about assignment to function
    asyncio.to_thread = blocking_to_thread # type: ignore

    # We need to recreate tasks because coroutines are consumed
    # Reset mocks just in case (though not strictly needed as they return same values)

    print("Running unoptimized benchmark...")
    start_time = time.perf_counter()
    tasks = [service.reset_password(request) for _ in range(concurrent_requests)]
    await asyncio.gather(*tasks)
    end_time = time.perf_counter()
    unoptimized_duration = end_time - start_time
    print(f"Unoptimized (Blocking) Duration:     {unoptimized_duration:.4f}s")

    # Restore
    asyncio.to_thread = original_to_thread

    # Calculate Improvement
    speedup = unoptimized_duration / optimized_duration
    print(f"\nSpeedup: {speedup:.2f}x")

    if speedup > 1.5:
        print("✅ Performance improvement verified!")
    else:
        print("⚠️ Performance improvement negligible or negative.")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
