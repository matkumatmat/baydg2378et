from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from unittest.mock import AsyncMock, Mock

from app.domain.authentication.User import User
from app.domain.payment.Payment import Payment
from app.domain.balance.UserBalance import UserBalance
from app.domain.access.QuotaUsage import QuotaUsage
from app.domain.access.RateLimitTracker import RateLimitTracker
from app.domain.factory.object.ValueObject import (
    PaymentStatus,
    QuotaResetPeriod,
)


@pytest.fixture
def mock_uuid():
    return uuid4()


@pytest.fixture
def mock_datetime():
    return datetime(2025, 1, 23, 10, 30, 0)


@pytest.fixture
def test_user(mock_uuid, mock_datetime):
    return User(
        id=mock_uuid,
        username="testuser",
        email="test@example.com",
        phone="+6281234567890",
        region="ID",
        company="TestCompany",
        password="hashed_password_here",
        is_active=True,
        actived_at=mock_datetime,
        inactived_at=None,
        is_verified=True,
        verified_at=mock_datetime,
        created_at=mock_datetime,
        updated_at=mock_datetime,
        deleted=False,
        deleted_at=None,
    )


@pytest.fixture
def test_payment(mock_uuid, mock_datetime):
    return Payment(
        id=mock_uuid,
        user_id=uuid4(),
        user_plan_id=uuid4(),
        amount=Decimal("100.00"),
        currency="USD",
        payment_status=PaymentStatus.PENDING,
        payment_method_id=uuid4(),
        payment_gateway="stripe",
        payment_gateway_transaction_id=None,
        payment_gateway_metadata={},
        paid_at=None,
        failed_reason=None,
        refunded_at=None,
        refund_reason=None,
        created_at=mock_datetime,
        updated_at=mock_datetime,
    )


@pytest.fixture
def test_user_balance(mock_uuid, mock_datetime):
    return UserBalance(
        id=mock_uuid,
        user_id=uuid4(),
        current_balance=Decimal("1000.00"),
        currency="USD",
        total_credited=Decimal("1000.00"),
        total_debited=Decimal("0.00"),
        last_transaction_at=None,
        created_at=mock_datetime,
        updated_at=mock_datetime,
    )


@pytest.fixture
def test_quota_usage(mock_uuid, mock_datetime):
    return QuotaUsage(
        id=mock_uuid,
        user_id=uuid4(),
        service_id=uuid4(),
        plan_id=uuid4(),
        quota_type="api_calls",
        current_usage=10,
        quota_limit=50,
        reset_at=mock_datetime + timedelta(days=1),
        period=QuotaResetPeriod.DAILY,
        created_at=mock_datetime,
        updated_at=mock_datetime,
    )


@pytest.fixture
def test_rate_limit_tracker(mock_uuid, mock_datetime):
    return RateLimitTracker(
        id=mock_uuid,
        user_id=uuid4(),
        service_id=uuid4(),
        endpoint="/api/endpoint",
        window_start=mock_datetime,
        window_duration_seconds=60,
        max_requests=10,
        current_requests=5,
        created_at=mock_datetime,
        updated_at=mock_datetime,
    )


@pytest.fixture
def mock_user_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_id = AsyncMock(return_value=None)
    repository.find_by_email = AsyncMock(return_value=None)
    repository.find_by_phone = AsyncMock(return_value=None)
    repository.find_by_username = AsyncMock(return_value=None)
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_session_storage():
    storage = AsyncMock()
    storage.create_session = AsyncMock(return_value=uuid4())
    storage.get_session = AsyncMock(return_value=None)
    storage.validate_session = AsyncMock(return_value=True)
    storage.update_session_retry_count = AsyncMock(return_value=1)
    storage.get_session_retry_count = AsyncMock(return_value=0)
    storage.revoke_session = AsyncMock(return_value=True)
    storage.get_session_by_fingerprint = AsyncMock(return_value=None)
    return storage


@pytest.fixture
def mock_otp_storage():
    storage = AsyncMock()
    storage.store_otp = AsyncMock(return_value=True)
    storage.get_otp = AsyncMock(return_value=None)
    storage.validate_otp = AsyncMock(return_value=True)
    storage.mark_otp_used = AsyncMock(return_value=True)
    storage.is_otp_used = AsyncMock(return_value=False)
    storage.increment_otp_retry = AsyncMock(return_value=1)
    storage.get_otp_retry_count = AsyncMock(return_value=0)
    storage.delete_otp = AsyncMock(return_value=True)
    storage.reset_otp = AsyncMock(return_value=True)
    storage.get_otp_by_fingerprint_rate_limit = AsyncMock(return_value=0)
    return storage


@pytest.fixture
def mock_payment_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_id = AsyncMock(return_value=None)
    repository.find_by_user_id = AsyncMock(return_value=[])
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_balance_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_user_id = AsyncMock(return_value=None)
    repository.find_by_currency = AsyncMock(return_value=None)
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_quota_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_user_and_service = AsyncMock(return_value=None)
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_rate_limit_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_user_service_endpoint = AsyncMock(return_value=None)
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_service_repository():
    repository = AsyncMock()
    repository.save = AsyncMock(return_value=None)
    repository.find_by_id = AsyncMock(return_value=None)
    repository.find_by_name = AsyncMock(return_value=None)
    repository.update = AsyncMock(return_value=None)
    return repository


@pytest.fixture
def mock_uow():
    uow = AsyncMock()
    uow.commit = AsyncMock(return_value=None)
    uow.rollback = AsyncMock(return_value=None)
    return uow


@pytest.fixture
def mock_datetime_converter():
    converter = Mock()
    converter.get_current_datetime = Mock(return_value=datetime(2025, 1, 23, 10, 30, 0))
    converter.to_timestamp = Mock(return_value=1706007000.0)
    converter.from_timestamp = Mock(return_value=datetime(2025, 1, 23, 10, 30, 0))
    return converter


@pytest.fixture
def mock_uuid_generator():
    generator = Mock()
    generator.generate = Mock(return_value=uuid4())
    return generator
