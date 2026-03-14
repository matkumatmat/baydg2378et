import asyncio
import time
from app.application.utils.Cryptography import Salter

def benchmark_sync_verify(hasher, password, hashed):
    start = time.perf_counter()
    hasher.verify_password(password, hashed)
    end = time.perf_counter()
    return end - start

async def benchmark_async_verify(hasher, password, hashed):
    start = time.perf_counter()
    await asyncio.to_thread(hasher.verify_password, password, hashed)
    end = time.perf_counter()
    return end - start

async def run_concurrent_verifications(hasher, password, hashed, count, use_thread):
    start = time.perf_counter()
    if use_thread:
        tasks = [asyncio.to_thread(hasher.verify_password, password, hashed) for _ in range(count)]
        await asyncio.gather(*tasks)
    else:
        # Simulate blocking the event loop
        async def blocking_task():
            hasher.verify_password(password, hashed)

        tasks = [blocking_task() for _ in range(count)]
        await asyncio.gather(*tasks)
    end = time.perf_counter()
    return end - start

async def main():
    hasher = Salter(salt="test_salt")
    password = "SuperSecretPassword123!"
    hashed = hasher.hash_password(password)

    # Warmup
    hasher.verify_password(password, hashed)

    count = 10

    # Run blocking
    blocking_time = await run_concurrent_verifications(hasher, password, hashed, count, use_thread=False)
    print(f"Blocking verification time ({count} concurrent): {blocking_time:.4f}s")

    # Run thread pool
    thread_pool_time = await run_concurrent_verifications(hasher, password, hashed, count, use_thread=True)
    print(f"Thread pool verification time ({count} concurrent): {thread_pool_time:.4f}s")

if __name__ == "__main__":
    asyncio.run(main())
