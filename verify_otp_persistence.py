import asyncio
import sys
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime

# --- MOCK MODULES ---
mock_env_settings = MagicMock()
mock_env_settings.Settings = MagicMock()
mock_env_settings.JWTSettings = MagicMock()
sys.modules["app.env"] = MagicMock()
sys.modules["app.env.Settings"] = mock_env_settings

from app.infrastructure.dependencies import Dependencies

# --- SIMULATE DATABASE CONNECTION & SESSION ---
class MockDbConnection:
    def __init__(self):
        self.session_active = False
        self.committed = False

    async def get_session(self):
        self.session_active = True
        print("    [DB] Session OPENED")
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock(side_effect=self._commit_session)
        mock_session.rollback = AsyncMock(side_effect=self._rollback_session)
        mock_session.close = AsyncMock(side_effect=self._close_session)
        try:
            yield mock_session
        finally:
            await mock_session.close()

    async def _close_session(self):
        self.session_active = False
        print("    [DB] Session CLOSED")

    async def _commit_session(self):
        self.committed = True
        print("    [DB] Session COMMITTED")

    async def _rollback_session(self):
        print("    [DB] Session ROLLED BACK")

async def verify_otp_commit():
    print("\n=== Verifying Background OTP Persistence ===")

    # Setup Dependencies
    mock_settings = MagicMock()
    mock_settings.database.url = "postgresql://test"
    deps = Dependencies(mock_settings)

    # Mock DB Connection in Deps
    db_conn = MockDbConnection()
    deps.db_connection = db_conn

    # Mock other deps helpers
    deps.redis_connection = AsyncMock()
    deps.redis_connection.get_client.return_value = AsyncMock()

    # Execute the scope
    print("    [Task] Entering OTP Service Scope...")
    async with deps.get_otp_service_scope() as service:
        print("    [Task] Service yielded. Performing work...")
        # Simulate work (send_otp saves to repo)
        pass
        # Context manager exits here

    # Check Commit
    if db_conn.committed:
        print("\nPASS: Database session was COMMITTED.")
    else:
        print("\nFAIL: Database session was NOT COMMITTED.")

if __name__ == "__main__":
    asyncio.run(verify_otp_commit())
