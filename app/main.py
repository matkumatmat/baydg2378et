from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.infrastructure.adapter.http.AuthenticationController import router as auth_router
from app.infrastructure.adapter.http.UserProfileController import router as profile_router
from app.infrastructure.dependencies import get_global_deps
from app.env.Settings import Settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    deps = await get_global_deps()
    yield
    # Shutdown
    await deps.cleanup()

# Load settings for middleware configuration
# Note: We load settings here to configure middleware at startup.
# In a real production scenario, we might want to dependency inject this,
# but middleware needs to be added at app creation time.
from app.config.SettingsLoader import SettingsLoader
settings = SettingsLoader.load()

app = FastAPI(
    title="Authentication Service",
    description="Scalable authentication service for multi-microservices architecture",
    version="0.1.0",
    lifespan=lifespan
)

# Add Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.server.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Optional: Add TrustedHostMiddleware if we want to enforce HOST header checks
# app.add_middleware(
#     TrustedHostMiddleware,
#     allowed_hosts=settings.server.allowed_origins # or specific list
# )

app.include_router(auth_router)
app.include_router(profile_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
