import pytest
from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from datetime import datetime, timezone, UTC

from app.application.user.session.SessionLookupService import SessionLookupService
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionStatus, SessionType

class TestSessionLookupService:
    @pytest.fixture
    def mock_redis(self):
        return AsyncMock()

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def mock_datetime_utils(self):
        return Mock()

    @pytest.fixture
    def lookup_service(self, mock_redis, mock_db, mock_datetime_utils):
        return SessionLookupService(
            redis_repo=mock_redis,
            db_repo=mock_db,
            datetime_utils=mock_datetime_utils
        )

    @pytest.mark.asyncio
    async def test_find_by_id_redis_hit(self, lookup_service, mock_redis, mock_db):
        """Test finding session by ID when present in Redis"""
        # Arrange
        session_id = uuid4()
        expected_session = SessionDomain(
            id=session_id,
            created_at=datetime.now(UTC),
            expired_at=datetime.now(UTC),
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE
        )
        mock_redis.get_by_id.return_value = expected_session

        # Act
        result = await lookup_service.get_by_id(session_id)

        # Assert
        assert result == expected_session
        mock_redis.get_by_id.assert_called_once_with(session_id)
        mock_db.get_by_id.assert_not_called()

    @pytest.mark.asyncio
    async def test_find_by_id_redis_miss_db_hit(self, lookup_service, mock_redis, mock_db):
        """Test finding session by ID when missed in Redis but found in DB"""
        # Arrange
        session_id = uuid4()
        expected_session = SessionDomain(
            id=session_id,
            created_at=datetime.now(UTC),
            expired_at=datetime.now(UTC),
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE
        )
        mock_redis.get_by_id.return_value = None
        mock_db.get_by_id.return_value = expected_session

        # Act
        result = await lookup_service.get_by_id(session_id)

        # Assert
        assert result == expected_session
        mock_redis.get_by_id.assert_called_once_with(session_id)
        mock_db.get_by_id.assert_called_once_with(session_id)

        # Verify cache population (Cache-Aside)
        mock_redis.save.assert_called_once_with(expected_session)

    @pytest.mark.asyncio
    async def test_find_by_id_redis_population_error(self, lookup_service, mock_redis, mock_db):
        """Test that Redis save failure during population is handled gracefully"""
        # Arrange
        session_id = uuid4()
        expected_session = SessionDomain(
            id=session_id,
            created_at=datetime.now(UTC),
            expired_at=datetime.now(UTC),
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE
        )
        mock_redis.get_by_id.return_value = None
        mock_db.get_by_id.return_value = expected_session
        mock_redis.save.side_effect = Exception("Redis error")

        # Act
        result = await lookup_service.get_by_id(session_id)

        # Assert
        assert result == expected_session
        mock_redis.save.assert_called_once_with(expected_session)
        # Should not raise exception

    @pytest.mark.asyncio
    async def test_find_by_id_miss_both(self, lookup_service, mock_redis, mock_db):
        """Test finding session by ID when missing in both"""
        # Arrange
        session_id = uuid4()
        mock_redis.get_by_id.return_value = None
        mock_db.get_by_id.return_value = None

        # Act
        result = await lookup_service.get_by_id(session_id)

        # Assert
        assert result is None
        mock_redis.get_by_id.assert_called_once()
        mock_db.get_by_id.assert_called_once()
        mock_redis.save.assert_not_called()

    @pytest.mark.asyncio
    async def test_save_writes_to_both(self, lookup_service, mock_redis, mock_db):
        """Test saving session writes to both Redis and DB"""
        # Arrange
        session = SessionDomain(
            id=uuid4(),
            created_at=datetime.now(UTC),
            expired_at=datetime.now(UTC),
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE
        )

        # Act
        await lookup_service.save(session)

        # Assert
        mock_redis.save.assert_called_once_with(session)
        mock_db.save.assert_called_once_with(session)

    @pytest.mark.asyncio
    async def test_delete_removes_from_both(self, lookup_service, mock_redis, mock_db):
        """Test deleting session removes from both Redis and DB"""
        # Arrange
        session_id = uuid4()

        # Act
        await lookup_service.delete(session_id)

        # Assert
        mock_redis.delete.assert_called_once_with(session_id)
        mock_db.delete.assert_called_once_with(session_id)
