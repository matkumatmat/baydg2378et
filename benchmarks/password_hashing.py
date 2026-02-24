import asyncio
import time
from app.application.utils.Cryptography import Salter

# Constants
ITERATIONS = 50  # Increased iterations for better measurement
PASSWORD = "my_secure_password"
SALT = "some_random_salt"

async def blocking_task(salter, password):
    # This simulates calling the synchronous method directly in an async function
    # It blocks the event loop
    return salter.hash_password(password)

async def non_blocking_task(salter, password):
    # This uses asyncio.to_thread to offload to a thread pool
    return await asyncio.to_thread(salter.hash_password, password)

async def run_benchmark(label, task_func, salter, iterations):
    start_time = time.perf_counter()
    tasks = [task_func(salter, PASSWORD) for _ in range(iterations)]
    await asyncio.gather(*tasks)
    end_time = time.perf_counter()
    duration = end_time - start_time
    print(f"{label}: {duration:.4f} seconds for {iterations} iterations")
    return duration

async def main():
    salter = Salter(salt=SALT)

    print(f"Benchmarking password hashing with {ITERATIONS} concurrent tasks...")

    # 1. Blocking Benchmark
    # Note: running blocking code in async loop will serialize execution
    print("\nRunning Blocking Benchmark (Simulating bad implementation)...")
    blocking_duration = await run_benchmark("Blocking", blocking_task, salter, ITERATIONS)

    # 2. Non-Blocking Benchmark
    print("\nRunning Non-Blocking Benchmark (Optimized implementation)...")
    non_blocking_duration = await run_benchmark("Non-Blocking", non_blocking_task, salter, ITERATIONS)

    # Improvement calculation
    if non_blocking_duration > 0:
        improvement = blocking_duration / non_blocking_duration
        print(f"\nSpeedup: {improvement:.2f}x")
    else:
        print("\nNon-blocking duration was 0, cannot calculate speedup.")

if __name__ == "__main__":
    asyncio.run(main())
