import asyncio
import time
import base64
import hashlib
from app.application.utils.Cryptography import Salter

async def test_synchronous_verification():
    salter = Salter(salt="test_salt")
    password = "supersecretpassword"
    hashed_password = salter.hash_password(password)

    start_time = time.perf_counter()
    # Blocking call in async context
    for _ in range(100):
        salter.verify_password(password, hashed_password)
    end_time = time.perf_counter()

    print(f"Synchronous Verification: {end_time - start_time:.4f} seconds")

async def test_asynchronous_verification():
    salter = Salter(salt="test_salt")
    password = "supersecretpassword"
    hashed_password = salter.hash_password(password)

    start_time = time.perf_counter()
    # Offloaded to thread pool
    tasks = [
        asyncio.to_thread(salter.verify_password, password, hashed_password)
        for _ in range(100)
    ]
    await asyncio.gather(*tasks)
    end_time = time.perf_counter()

    print(f"Asynchronous Verification (Thread Pool): {end_time - start_time:.4f} seconds")

async def main():
    print("Running benchmarks...")
    await test_synchronous_verification()
    await test_asynchronous_verification()

if __name__ == "__main__":
    asyncio.run(main())
