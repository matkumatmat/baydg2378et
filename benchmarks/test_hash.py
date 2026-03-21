import asyncio
import time

from app.application.utils.Cryptography import Salter

async def main():
    salt = "my_super_secret_key_123456789012"
    hasher = Salter(salt)
    password = "MySuperSecretPassword123!"

    # Generate hash
    hashed = hasher.hash_password(password)

    print("Testing password verification...")

    # Synchronous verification
    start = time.time()
    for _ in range(100):
        hasher.verify_password(password, hashed)
    sync_time = time.time() - start

    print(f"Sync verification time for 100 iterations: {sync_time:.4f}s")

    # Asynchronous verification
    start = time.time()
    tasks = []
    for _ in range(100):
        tasks.append(asyncio.to_thread(hasher.verify_password, password, hashed))
    await asyncio.gather(*tasks)
    async_time = time.time() - start

    print(f"Async verification time for 100 iterations: {async_time:.4f}s")

    if sync_time > async_time:
        print(f"Improvement: {(sync_time / async_time):.2f}x faster with asyncio.to_thread")
    else:
        print(f"No improvement. Async time / Sync time: {(async_time / sync_time):.2f}x")

if __name__ == "__main__":
    asyncio.run(main())
