import asyncio
import time
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

from app.application.utils.Cryptography import Salter

# Mock settings
SALT = "test_salt_very_secure_123"
PASSWORD = "new_secure_password_456!"

async def blocking_reset_simulation(n=20):
    salter = Salter(SALT)
    print(f"\n--- Starting Blocking Reset Simulation (n={n}) ---")
    start_time = time.perf_counter()

    for _ in range(n):
        # Simulating blocking call in the main thread (service level without asyncio.to_thread)
        salter.hash_password(PASSWORD)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Blocking implementation took: {duration:.4f} seconds")
    return duration

async def non_blocking_reset_simulation(n=20):
    salter = Salter(SALT)
    print(f"\n--- Starting Non-Blocking (Optimized) Reset Simulation (n={n}) ---")
    start_time = time.perf_counter()

    tasks = []
    for _ in range(n):
        # This mimics the behavior in UserForgetPasswordService.reset_password
        tasks.append(asyncio.to_thread(salter.hash_password, PASSWORD))

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"Non-blocking implementation took: {duration:.4f} seconds")
    return duration

async def main():
    print("Initializing Benchmark...")
    # Warmup
    Salter(SALT).hash_password(PASSWORD)

    n_iterations = 50

    blocking_time = await blocking_reset_simulation(n_iterations)
    non_blocking_time = await non_blocking_reset_simulation(n_iterations)

    print(f"\n--- Results ---")
    print(f"Blocking Total Time: {blocking_time:.4f}s")
    print(f"Non-Blocking Total Time: {non_blocking_time:.4f}s")

    if non_blocking_time > 0:
        improvement = blocking_time / non_blocking_time
        print(f"Speedup Factor: {improvement:.2f}x")
    else:
        print("Non-blocking time was 0, cannot calculate speedup.")

if __name__ == "__main__":
    asyncio.run(main())
