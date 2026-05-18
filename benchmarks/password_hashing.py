import asyncio
import time
import timeit
from app.application.utils.Cryptography import Salter

salter = Salter("my_super_secret_salt")

def sync_hash():
    salter.hash_password("my_super_secret_password")

async def test_performance():
    print("Running sync loop...")
    start_time = time.perf_counter()
    for _ in range(100):
        salter.hash_password("my_super_secret_password")
    sync_time = time.perf_counter() - start_time
    print(f"Sync time (100 iterations): {sync_time:.4f}s")

    print("Running async loop...")
    start_time = time.perf_counter()
    tasks = [asyncio.to_thread(salter.hash_password, "my_super_secret_password") for _ in range(100)]
    await asyncio.gather(*tasks)
    async_time = time.perf_counter() - start_time
    print(f"Async time (100 iterations): {async_time:.4f}s")

if __name__ == "__main__":
    asyncio.run(test_performance())
