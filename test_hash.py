from app.application.utils.Cryptography import Salter
import inspect

salter = Salter("salt")
print(f"hash_password is coroutine function: {inspect.iscoroutinefunction(salter.hash_password)}")
print(f"verify_password is coroutine function: {inspect.iscoroutinefunction(salter.verify_password)}")
