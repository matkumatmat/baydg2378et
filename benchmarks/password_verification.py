import asyncio
import time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import hashlib

class MockSalter:
    def __init__(self, salt: str):
        self._salt = salt.encode()

    def hash_password(self, password: str) -> str:
        pwd_bytes = password.encode()
        hashed = hashlib.pbkdf2_hmac('sha256', pwd_bytes, self._salt, 100000)
        return base64.b64encode(hashed).decode()

    def verify_password(self, password: str, hashed_password: str) -> bool:
        return self.hash_password(password) == hashed_password


async def concurrent_task():
    """Simulates other work on the event loop, measuring blockage."""
    start_time = time.perf_counter()
    # sleep for 10ms, ideally it wakes up near 10ms.
    await asyncio.sleep(0.01)
    end_time = time.perf_counter()
    return end_time - start_time


async def run_sync_verification(salter, password, hashed):
    # This blocks the event loop
    return salter.verify_password(password, hashed)


async def run_async_verification(salter, password, hashed):
    # This offloads to a thread pool
    return await asyncio.to_thread(salter.verify_password, password, hashed)


async def main():
    salter = MockSalter("somesalt")
    password = "MySuperSecretPassword123!"
    hashed = salter.hash_password(password)

    print("--- Baseline: Synchronous Verification (Blocking Event Loop) ---")
    start = time.perf_counter()

    # Run 10 verifications and 10 small sleeps concurrently
    tasks = []
    for _ in range(10):
        tasks.append(run_sync_verification(salter, password, hashed))

    sleep_tasks = []
    for _ in range(10):
        sleep_tasks.append(concurrent_task())

    all_results = await asyncio.gather(*tasks, *sleep_tasks)
    end = time.perf_counter()

    sync_time = end - start
    sleep_delays_sync = all_results[10:]
    max_delay_sync = max(sleep_delays_sync)

    print(f"Total time for 10 verifications: {sync_time:.4f}s")
    print(f"Max sleep delay (expected ~0.01s): {max_delay_sync:.4f}s")

    print("\n--- Optimized: Asyncio.to_thread Verification (Non-Blocking) ---")
    start = time.perf_counter()

    # Run 10 verifications and 10 small sleeps concurrently
    tasks = []
    for _ in range(10):
        tasks.append(run_async_verification(salter, password, hashed))

    sleep_tasks = []
    for _ in range(10):
        sleep_tasks.append(concurrent_task())

    all_results = await asyncio.gather(*tasks, *sleep_tasks)
    end = time.perf_counter()

    async_time = end - start
    sleep_delays_async = all_results[10:]
    max_delay_async = max(sleep_delays_async)

    print(f"Total time for 10 verifications: {async_time:.4f}s")
    print(f"Max sleep delay (expected ~0.01s): {max_delay_async:.4f}s")

    speedup = sync_time / async_time
    print(f"\nSpeedup: {speedup:.2f}x")
    print(f"Event loop blockage reduced from {max_delay_sync:.4f}s to {max_delay_async:.4f}s")

if __name__ == "__main__":
    asyncio.run(main())
