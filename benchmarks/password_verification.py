import time
import asyncio
from app.application.utils.Cryptography import Salter

async def test_sync_verification(salter, password, hashed_password):
    start = time.time()
    for _ in range(50):
        salter.verify_password(password, hashed_password)
    end = time.time()
    return end - start

async def test_async_verification(salter, password, hashed_password):
    start = time.time()
    tasks = [asyncio.to_thread(salter.verify_password, password, hashed_password) for _ in range(50)]
    await asyncio.gather(*tasks)
    end = time.time()
    return end - start

async def main():
    salter = Salter("test_salt_1234567890")
    password = "MySuperSecretPassword123!"
    hashed_password = salter.hash_password(password)

    sync_time = await test_sync_verification(salter, password, hashed_password)
    print(f"Sync Verification 50 times: {sync_time:.4f}s")

    async_time = await test_async_verification(salter, password, hashed_password)
    print(f"Async Verification 50 times: {async_time:.4f}s")

    if sync_time > 0:
        improvement = (sync_time - async_time) / sync_time * 100
        print(f"Improvement: {improvement:.2f}%")

if __name__ == "__main__":
    asyncio.run(main())
