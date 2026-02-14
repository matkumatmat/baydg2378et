import asyncio
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor

# Add project root to sys.path
sys.path.append(os.getcwd())

from app.application.utils.Cryptography import Salter

# Mock settings
SALT = "forget_password_salt_secure_123"
PASSWORD = "new_secure_password_reset_123!"

async def blocking_hash_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Blocking Hash Test (Forget Password Reset Simulation) (n={n}) ---")
    start_time = time.perf_counter()

    # This simulates blocking the event loop
    results = []
    for _ in range(n):
        # In a real async app, this would block other coroutines
        h = salter.hash_password(PASSWORD)
        results.append(h)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Blocking implementation took: {duration:.4f} seconds")
    return duration

async def non_blocking_hash_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Non-Blocking (asyncio.to_thread) Hash Test (Forget Password Reset Simulation) (n={n}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n):
        # usage of asyncio.to_thread to offload to thread pool
        tasks.append(asyncio.to_thread(salter.hash_password, PASSWORD))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Non-blocking (concurrent) implementation took: {duration:.4f} seconds")
    return duration

async def main():
    print("Initializing Benchmark for Forget Password Hashing Optimization...")
    # Warmup
    Salter(SALT).hash_password(PASSWORD)

    n_iterations = 50

    blocking_time = await blocking_hash_test(n_iterations)
    non_blocking_time = await non_blocking_hash_test(n_iterations)

    print(f"\n--- Results ---")
    print(f"Blocking Total Time: {blocking_time:.4f}s")
    print(f"Non-Blocking Total Time: {non_blocking_time:.4f}s")

    improvement = blocking_time / non_blocking_time
    print(f"Speedup Factor (Concurrency): {improvement:.2f}x")
    print("Note: The 'Non-Blocking' version runs in parallel threads, utilizing multi-core CPU better for these tasks.")

if __name__ == "__main__":
    asyncio.run(main())
