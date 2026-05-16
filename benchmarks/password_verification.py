import asyncio
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor

sys.path.append(os.getcwd())

from app.application.utils.Cryptography import Salter

SALT = "test_salt_very_secure_123"
PASSWORD = "my_secure_password_123!"
HASHED = Salter(SALT).hash_password(PASSWORD)

async def blocking_verify_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Blocking Verify Test (n={n}) ---")
    start_time = time.perf_counter()

    results = []
    for _ in range(n):
        v = salter.verify_password(PASSWORD, HASHED)
        results.append(v)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Blocking implementation took: {duration:.4f} seconds")
    return duration

async def non_blocking_verify_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Non-Blocking (asyncio.to_thread) Verify Test (n={n}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n):
        tasks.append(asyncio.to_thread(salter.verify_password, PASSWORD, HASHED))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Non-blocking (concurrent) implementation took: {duration:.4f} seconds")
    return duration

async def main():
    print("Initializing Benchmark...")
    Salter(SALT).verify_password(PASSWORD, HASHED)

    n_iterations = 20

    blocking_time = await blocking_verify_test(n_iterations)
    non_blocking_time = await non_blocking_verify_test(n_iterations)

    print(f"\n--- Results ---")
    print(f"Blocking Total Time: {blocking_time:.4f}s")
    print(f"Non-Blocking Total Time: {non_blocking_time:.4f}s")

    improvement = blocking_time / non_blocking_time
    print(f"Speedup Factor (Concurrency): {improvement:.2f}x")

if __name__ == "__main__":
    asyncio.run(main())
