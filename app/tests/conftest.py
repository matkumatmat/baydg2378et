# tests/conftest.py
import asyncio
import pytest
from unittest.mock import AsyncMock, Mock, MagicMock
from uuid import uuid4, UUID
from datetime import datetime, timezone, timedelta

# Fixtures untuk common dependencies
@pytest.fixture
def mock_datetime_utils():
    """Mock DateTimeProtocol"""
    mock = Mock()
    mock.now_utc.return_value = datetime.now(timezone.UTC)
    mock.add_timedelta.return_value = datetime.now(timezone.UTC) + timedelta(minutes=5)
    return mock

@pytest.fixture
def mock_uuid_generator():
    """Mock UuidGeneratorProtocol"""
    mock = Mock()
    test_uuid = uuid4()
    mock.generate.return_value = test_uuid
    return mock

@pytest.fixture
def mock_salter():
    """Mock Salter/Cryptography utility"""
    mock = Mock()
    mock.hash_password.return_value = "hashed_password_123"
    return mock

@pytest.fixture
def mock_redis_client():
    """Mock Redis client"""
    mock = AsyncMock()
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=True)
    mock.exists = AsyncMock(return_value=False)
    mock.incr = AsyncMock(return_value=1)
    mock.ttl = AsyncMock(return_value=300)
    mock.expire = AsyncMock(return_value=True)
    return mock

@pytest.fixture
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()