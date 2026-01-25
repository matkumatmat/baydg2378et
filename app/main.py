from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.infrastructure.adapter.http.AuthenticationController import router as auth_router
from app.infrastructure.dependencies import get_global_deps
from app.env.Settings import Settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    deps = await get_global_deps()
    yield
    # Shutdown
    await deps.cleanup()

app = FastAPI(
    title="Authentication Service",
    description="Scalable authentication service for multi-microservices architecture",
    version="0.1.0",
    lifespan=lifespan
)

app.include_router(auth_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
