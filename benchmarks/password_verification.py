import asyncio
import time
from app.application.utils.Cryptography import Salter


async def test_performance():
    salter = Salter("test_salt")
    password = "MySecurePassword123!"
    hashed = salter.hash_password(password)

    # Synchronous blocking
    start_sync = time.perf_counter()
    for _ in range(10):
        salter.verify_password(password, hashed)
    end_sync = time.perf_counter()
    sync_time = end_sync - start_sync

    print(f"Synchronous verification (10x): {sync_time:.4f}s")

    # Asyncio to_thread
    start_async = time.perf_counter()
    tasks = [asyncio.to_thread(salter.verify_password, password, hashed) for _ in range(10)]
    await asyncio.gather(*tasks)
    end_async = time.perf_counter()
    async_time = end_async - start_async

    print(f"Asynchronous verification (10x via to_thread): {async_time:.4f}s")

    if async_time < sync_time:
        print(f"Improvement: {(sync_time - async_time) / sync_time * 100:.2f}% faster")


if __name__ == "__main__":
    asyncio.run(test_performance())
