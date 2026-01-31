import asyncio
import time
import sys
import os

# Add app to path
sys.path.append(os.getcwd())

from app.application.utils.Cryptography import Salter

# Setup
SALT = "test_salt"
PASSWORD = "my_secure_password"
ITERATIONS = 5 # Run multiple times to get a good measure

async def heartbeat():
    """Prints a dot every 0.1s to show event loop is running."""
    try:
        while True:
            await asyncio.sleep(0.1)
            print(".", end="", flush=True)
    except asyncio.CancelledError:
        pass

async def benchmark_sync(salter: Salter):
    print("\n--- Benchmarking Synchronous (Blocking) Hashing ---")
    start_time = time.time()

    # Start heartbeat
    heartbeat_task = asyncio.create_task(heartbeat())

    # Perform hashing synchronously
    # This WILL block the event loop, so heartbeat will stop printing dots
    for _ in range(ITERATIONS):
        salter.hash_password(PASSWORD)

    duration = time.time() - start_time
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

    print(f"\nTime taken: {duration:.4f}s")
    return duration

async def benchmark_async(salter: Salter):
    print("\n--- Benchmarking Asynchronous (Non-Blocking) Hashing ---")
    start_time = time.time()

    # Start heartbeat
    heartbeat_task = asyncio.create_task(heartbeat())

    # Perform hashing asynchronously using to_thread
    # This should NOT block the event loop, so heartbeat should continue printing dots
    tasks = []
    for _ in range(ITERATIONS):
        tasks.append(asyncio.to_thread(salter.hash_password, PASSWORD))

    await asyncio.gather(*tasks)

    duration = time.time() - start_time
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

    print(f"\nTime taken: {duration:.4f}s")
    return duration

async def main():
    salter = Salter(salt=SALT)

    sync_time = await benchmark_sync(salter)
    async_time = await benchmark_async(salter)

    print("\n--- Results ---")
    print(f"Synchronous time: {sync_time:.4f}s")
    print(f"Asynchronous time: {async_time:.4f}s")
    print("Observation: The synchronous version should have printed fewer dots (or none) during execution, while the asynchronous version should have printed dots continuously.")

if __name__ == "__main__":
    asyncio.run(main())
