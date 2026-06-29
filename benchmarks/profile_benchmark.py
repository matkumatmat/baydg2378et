import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

# We'll test UserProfileService change_password
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.application.user.profile.UserProfileService import UserProfileService
from app.application.user.profile.ProfileDTO import ChangePasswordRequestDTO
from app.application.utils.Cryptography import Salter
from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import UserRole
from pydantic import SecretStr

async def run_benchmark():
    # Setup dependencies
    user_repo = AsyncMock()
    otp_service = AsyncMock()
    session_repo = AsyncMock()
    session_mgmt = AsyncMock()

    # Real Salter to simulate CPU load
    hasher = Salter(salt="test_salt")
    uuid_gen = MagicMock()
    dt_utils = MagicMock()
    dt_utils.now_utc.return_value = datetime.now(timezone.utc)
    uow = AsyncMock()
    uow.__aenter__.return_value = uow
    uow.__aexit__.return_value = None

    service = UserProfileService(
        user_repository=user_repo,
        otp_service=otp_service,
        session_repository=session_repo,
        session_management_service=session_mgmt,
        password_hasher=hasher,
        uuid_generator=uuid_gen,
        datetime_utils=dt_utils,
        uow=uow
    )

    user_id = uuid4()
    original_password = "OldPassword123!"
    hashed_old = hasher.hash_password(original_password)

    # We need a new user object for each request to avoid concurrent modification issues during hashing
    def get_user():
        return User(
            id=user_id,
            username="testuser",
            email="test@example.com",
            phone="123456789",
            region="US",
            company="Test Corp",
            role=UserRole.USER,
            password=hasher.hash_password(original_password),
            is_active=True,
            is_verified=True,
            deleted=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            actived_at=None,
            inactived_at=None,
            verified_at=None
        )
    user_repo.find_by_id.side_effect = lambda x: get_user()

    request = ChangePasswordRequestDTO(
        old_password=original_password,
        new_password="NewPassword456!",
        confirm_password="NewPassword456!"
    )

    # We will simulate multiple concurrent requests to show event loop blocking
    async def make_request():
        await service.change_password(user_id, request)

    # We also have a background task to track event loop responsiveness
    async def event_loop_monitor():
        start_time = time.time()
        for i in range(10):
            await asyncio.sleep(0.01)
        end_time = time.time()
        return end_time - start_time

    # Run without optimization
    start_time = time.time()

    # Let's run 5 concurrent password changes and monitor the event loop
    monitor_task = asyncio.create_task(event_loop_monitor())
    tasks = [make_request() for _ in range(5)]
    await asyncio.gather(*tasks)
    monitor_duration = await monitor_task

    end_time = time.time()

    print(f"Total time for 5 concurrent requests: {end_time - start_time:.4f} seconds")
    print(f"Expected monitor time: ~0.1000 seconds")
    print(f"Actual monitor time (Event loop responsiveness): {monitor_duration:.4f} seconds")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
