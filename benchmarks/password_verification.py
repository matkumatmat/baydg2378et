import asyncio
import time
from app.application.utils.Cryptography import Salter

async def test_synchronous():
    salter = Salter("my_salt")
    hashed = salter.hash_password("my_password")
    start = time.perf_counter()
    for _ in range(10):
        salter.verify_password("my_password", hashed)
    end = time.perf_counter()
    print(f"Synchronous verification (10 times): {end - start:.4f} seconds")

async def test_asynchronous():
    salter = Salter("my_salt")
    hashed = salter.hash_password("my_password")
    start = time.perf_counter()
    tasks = [asyncio.to_thread(salter.verify_password, "my_password", hashed) for _ in range(10)]
    await asyncio.gather(*tasks)
    end = time.perf_counter()
    print(f"Asynchronous verification (10 concurrent times): {end - start:.4f} seconds")

async def main():
    print("Running baseline benchmarks...")
    await test_synchronous()
    await test_asynchronous()

if __name__ == "__main__":
    asyncio.run(main())
