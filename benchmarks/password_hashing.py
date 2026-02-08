import asyncio
import time
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

try:
    from app.application.utils.Cryptography import Salter
except ImportError:
    # If running from benchmarks/ directory
    sys.path.append(os.path.join(os.getcwd(), '..'))
    from app.application.utils.Cryptography import Salter

# Mock settings
SALT = "test_salt_very_secure_123"
PASSWORD = "my_secure_password_123!"

async def blocking_hash_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Blocking Hash Test (n={n}) ---")
    start_time = time.perf_counter()

    # This simulates blocking the event loop
    for _ in range(n):
        # In a real async app, this would block other coroutines
        salter.hash_password(PASSWORD)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Blocking implementation took: {duration:.4f} seconds")
    return duration

async def non_blocking_hash_test(n=10):
    salter = Salter(SALT)
    print(f"\n--- Starting Non-Blocking (asyncio.to_thread) Hash Test (n={n}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n):
        # usage of asyncio.to_thread to offload to thread pool
        # This allows other tasks to run on the event loop and potentially runs in parallel threads
        tasks.append(asyncio.to_thread(salter.hash_password, PASSWORD))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Non-blocking (concurrent) implementation took: {duration:.4f} seconds")
    return duration

async def main():
    print("Initializing Benchmark...")
    # Warmup
    Salter(SALT).hash_password(PASSWORD)

    n_iterations = 20

    blocking_time = await blocking_hash_test(n_iterations)
    non_blocking_time = await non_blocking_hash_test(n_iterations)

    print(f"\n--- Results ---")
    print(f"Blocking Total Time: {blocking_time:.4f}s")
    print(f"Non-Blocking Total Time: {non_blocking_time:.4f}s")

    if non_blocking_time > 0:
        improvement = blocking_time / non_blocking_time
        print(f"Speedup Factor (Concurrency): {improvement:.2f}x")
    else:
        print("Non-blocking time was 0, cannot calculate speedup.")

    print("Note: The 'Non-Blocking' version runs in parallel threads, utilizing multi-core CPU better for these tasks.")

if __name__ == "__main__":
    asyncio.run(main())
