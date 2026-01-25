from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.env.Settings import DatabaseSettings


class DatabaseConnection(ABC):
    @abstractmethod
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass


class AsyncPostgresConnection(DatabaseConnection):
    def __init__(self, settings: DatabaseSettings):
        self._settings = settings
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    async def initialize(self) -> None:
        self._engine = create_async_engine(
            str(self._settings.database_url),
            echo=self._settings.echo,
            pool_size=self._settings.pool_size,
            max_overflow=self._settings.max_overflow,
            pool_timeout=self._settings.pool_timeout,
            pool_pre_ping=True,
        )

        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        if self._session_factory is None:
            raise RuntimeError("Database connection not initialized. Call initialize() first.")

        # SQLAlchemy's async session context manager handles cleanup (close) automatically.
        # We only need to handle rollback on exception.
        async with self._session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            # No need for finally: await session.close() as context manager does it.

    async def close(self) -> None:
        if self._engine:
            await self._engine.dispose()
