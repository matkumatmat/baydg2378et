import asyncio
import time
from app.application.utils.Cryptography import Salter


async def test_synchronous_verification(salter, password, hashed_password, iterations):
    start_time = time.time()
    for _ in range(iterations):
        salter.verify_password(password, hashed_password)
    end_time = time.time()
    return end_time - start_time


async def test_asynchronous_verification(salter, password, hashed_password, iterations):
    start_time = time.time()
    tasks = [asyncio.to_thread(salter.verify_password, password, hashed_password) for _ in range(iterations)]
    await asyncio.gather(*tasks)
    end_time = time.time()
    return end_time - start_time


async def main():
    salter = Salter("test_salt")
    password = "test_password"
    hashed_password = salter.hash_password(password)
    iterations = 50

    print(f"Benchmarking password verification with {iterations} iterations...")

    sync_time = await test_synchronous_verification(salter, password, hashed_password, iterations)
    print(f"Synchronous verification (blocking loop): {sync_time:.4f} seconds")

    async_time = await test_asynchronous_verification(salter, password, hashed_password, iterations)
    print(f"Asynchronous verification (asyncio.to_thread): {async_time:.4f} seconds")

    improvement = sync_time / async_time if async_time > 0 else float("inf")
    print(f"Improvement factor: {improvement:.2f}x")


if __name__ == "__main__":
    asyncio.run(main())
