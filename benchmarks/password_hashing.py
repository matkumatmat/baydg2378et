import asyncio
import time
import os
import sys

# Add the project root to sys.path so we can import app modules
sys.path.append(os.getcwd())

from app.application.utils.Cryptography import Salter

async def benchmark():
    # Setup
    salt = "somesalt"
    salter = Salter(salt)
    password = "MySecurePassword123!"
    iterations = 50 # Number of concurrent hashes to simulate load

    print(f"Benchmarking Password Hashing with {iterations} iterations...")

    # synchronous (blocking event loop)
    # Note: We cannot truly simulate "blocking the event loop" impact without other tasks running,
    # but we can measure wall clock time for sequential execution vs parallel execution.
    # In a real async app, blocking the loop is disastrous for *other* requests.
    # Here we show that parallel execution via threads is faster due to GIL release.

    # 1. Sequential / Blocking
    start_time = time.time()
    for _ in range(iterations):
        salter.hash_password(password)
    end_time = time.time()
    sync_time = end_time - start_time
    print(f"Synchronous (Sequential/Blocking): {sync_time:.4f} seconds")

    # 2. Asynchronous (Thread Pool)
    start_time = time.time()
    tasks = []
    for _ in range(iterations):
        tasks.append(asyncio.to_thread(salter.hash_password, password))
    await asyncio.gather(*tasks)
    end_time = time.time()
    async_time = end_time - start_time
    print(f"Asynchronous (Thread Pool): {async_time:.4f} seconds")

    # Calculate speedup
    if async_time > 0:
        speedup = sync_time / async_time
        print(f"Speedup: {speedup:.2f}x")
    else:
        print("Async time too small to calculate speedup")

if __name__ == "__main__":
    asyncio.run(benchmark())
