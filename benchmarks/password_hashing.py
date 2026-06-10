import asyncio
import time
from app.application.utils.Cryptography import Salter


async def test_synchronous_hashing(salter, password, iterations):
    start_time = time.time()
    for _ in range(iterations):
        salter.hash_password(password)
    end_time = time.time()
    return end_time - start_time


async def test_asynchronous_hashing(salter, password, iterations):
    start_time = time.time()
    tasks = [asyncio.to_thread(salter.hash_password, password) for _ in range(iterations)]
    await asyncio.gather(*tasks)
    end_time = time.time()
    return end_time - start_time


async def main():
    salter = Salter("test_salt")
    password = "test_password"
    iterations = 50

    print(f"Benchmarking password hashing with {iterations} iterations...")

    sync_time = await test_synchronous_hashing(salter, password, iterations)
    print(f"Synchronous hashing (blocking loop): {sync_time:.4f} seconds")

    async_time = await test_asynchronous_hashing(salter, password, iterations)
    print(f"Asynchronous hashing (asyncio.to_thread): {async_time:.4f} seconds")

    improvement = sync_time / async_time if async_time > 0 else float("inf")
    print(f"Improvement factor: {improvement:.2f}x")


if __name__ == "__main__":
    asyncio.run(main())
