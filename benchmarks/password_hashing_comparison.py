import asyncio
import hashlib
import time
import base64
from concurrent.futures import ThreadPoolExecutor

# NOTE: We use a local simulation of Salter because the project environment
# lacks the 'cryptography' dependency required to import the actual class.
# The actual Salter class in app/application/utils/Cryptography.py is synchronous
# and uses pbkdf2_hmac, just like this simulation.
class Salter:
    def __init__(self, salt: str):
        self._salt = salt.encode()

    def hash_password(self, password: str) -> str:
        # Simulate blocking CPU work
        pwd_bytes = password.encode()
        # 100000 iterations is standard pbkdf2 as used in the project
        hashed = hashlib.pbkdf2_hmac('sha256', pwd_bytes, self._salt, 100000)
        return base64.b64encode(hashed).decode()

    def verify_password(self, password: str, hashed_password: str) -> bool:
        return self.hash_password(password) == hashed_password

SALT = "benchmark_salt_123"
PASSWORD = "benchmark_password_!@#"

async def blocking_test(n=5):
    salter = Salter(SALT)
    print(f"\n--- Starting Blocking Test (n={n}) ---")
    start_time = time.perf_counter()

    for _ in range(n):
        # Blocking call
        salter.hash_password(PASSWORD)

    duration = time.perf_counter() - start_time
    print(f"Blocking time: {duration:.4f}s")
    return duration

async def async_test(n=5):
    salter = Salter(SALT)
    print(f"\n--- Starting Async Test (n={n}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n):
        # Non-blocking call using asyncio.to_thread
        tasks.append(asyncio.to_thread(salter.hash_password, PASSWORD))

    await asyncio.gather(*tasks)

    duration = time.perf_counter() - start_time
    print(f"Async time: {duration:.4f}s")
    return duration

async def main():
    n = 20
    print(f"Running benchmark with {n} iterations...")

    blocking_duration = await blocking_test(n)
    async_duration = await async_test(n)

    speedup = blocking_duration / async_duration
    print(f"\nSpeedup: {speedup:.2f}x")

if __name__ == "__main__":
    asyncio.run(main())
