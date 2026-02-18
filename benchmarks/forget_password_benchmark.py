import asyncio
import time
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime

from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService
from app.application.user.forget_password.ForgetPasswordDTO import ResetPasswordRequestDTO
from app.domain.authentication.User import User
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType
from app.application.utils.Cryptography import Salter
from app.application.utils.DateTime import DateTimeConverter
from app.application.utils.UuidGenerator import UuidGenerator

# Configuration
N_ITERATIONS = 50
SALT = "benchmark_salt_secret"

class BenchmarkUserForgetPasswordService:
    def __init__(self):
        self.salter = Salter(SALT)
        self.uuid_gen = UuidGenerator()
        self.dt_utils = DateTimeConverter()

        # Mocks
        self.user_repo = AsyncMock()
        self.session_repo = AsyncMock()
        self.otp_service = AsyncMock()
        self.uow = AsyncMock()

        # Service
        self.service = UserForgetPasswordService(
            user_repository=self.user_repo,
            session_repository=self.session_repo,
            otp_service=self.otp_service,
            password_hasher=self.salter,
            uuid_generator=self.uuid_gen,
            datetime_utils=self.dt_utils,
            uow=self.uow
        )

    async def setup_data(self):
        user_id = uuid4()
        session_id = uuid4()

        self.user = User(
            id=user_id, username="bench", email="bench@test.com", phone="123", region="r", company="c",
            password="old_hashed_password", role="user", is_active=True,
            created_at=datetime.now(), updated_at=datetime.now(),
            actived_at=None, inactived_at=None, is_verified=True, verified_at=None, deleted=False
        )

        self.session = SessionDomain(
            id=session_id, created_at=datetime.now(), expired_at=datetime.now(),
            session_type=SessionType.REQUEST, status=SessionStatus.ACTIVE,
            user_id=user_id,
            payload={"verified": True}
        )

        self.user_repo.find_by_id.return_value = self.user
        self.session_repo.get_by_id.return_value = self.session

        self.request = ResetPasswordRequestDTO(
            session_id=session_id,
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )

    async def run_benchmark(self):
        await self.setup_data()

        start_time = time.perf_counter()

        # Create tasks for concurrent execution
        tasks = []
        for _ in range(N_ITERATIONS):
            # We need to setup data or at least ensure mocks return correctly for each call
            # Since mocks are reused and return values are static objects, it should be fine.
            tasks.append(self.service.reset_password(self.request))

        await asyncio.gather(*tasks)

        end_time = time.perf_counter()
        return end_time - start_time

async def main():
    print(f"Initializing Benchmark (N={N_ITERATIONS})...")

    benchmark = BenchmarkUserForgetPasswordService()

    print(f"--- Starting Async Reset Password Benchmark ---")
    total_time = await benchmark.run_benchmark()

    print(f"Total Time: {total_time:.4f}s")
    print(f"Avg Time per Request: {total_time / N_ITERATIONS:.4f}s")
    print(f"Requests per Second: {N_ITERATIONS / total_time:.2f}")

if __name__ == "__main__":
    asyncio.run(main())
