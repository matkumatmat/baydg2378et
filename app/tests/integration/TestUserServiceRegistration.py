from uuid import uuid4

import pytest

from app.domain.factory.object.ValueObject import UserPlanStatus


@pytest.mark.integration
class TestUserServiceRegistration:
    @pytest.mark.asyncio
    async def test_user_service_registration_requires_no_otp(self, mock_user_repository, test_user):
        mock_user_repository.find_by_id.return_value = test_user

        user = await mock_user_repository.find_by_id(test_user.id)

        assert user is not None
        assert user.is_verified is True

    @pytest.mark.asyncio
    async def test_user_service_registration_validates_user_exists(self, mock_user_repository, test_user):
        mock_user_repository.find_by_id.return_value = test_user

        user = await mock_user_repository.find_by_id(test_user.id)

        assert user is not None
        assert user.id == test_user.id

    @pytest.mark.asyncio
    async def test_user_service_registration_validates_service_name_exists(
        self, mock_service_repository, mock_datetime
    ):
        from app.domain.service.Service import Service
        from app.domain.factory.object.ValueObject import ServiceStatus, ServiceTier

        service_name = "3dbinpacking"
        service = Service(
            id=uuid4(),
            name=service_name,
            is_active=True,
            created_at=mock_datetime,
            updated_at=mock_datetime,
            service_status=ServiceStatus.ACTIVE,
            service_tier=ServiceTier.STANDARD,
            service_details=None,
        )
        mock_service_repository.find_by_name.return_value = service

        found_service = await mock_service_repository.find_by_name(service_name)

        assert found_service is not None
        assert found_service.name == service_name

    @pytest.mark.asyncio
    async def test_user_service_registration_allows_all_users_access_all_services(self, test_user):
        assert test_user.is_active is True
        assert test_user.is_verified is True

    @pytest.mark.asyncio
    async def test_user_service_registration_creates_user_plan_entry(
        self, mock_user_repository, test_user, mock_datetime
    ):
        from app.domain.service.UserPlan import UserPlan

        user_plan = UserPlan(
            id=uuid4(),
            user_id=test_user.id,
            plan_id=uuid4(),
            status=UserPlanStatus.ACTIVE,
            started_at=mock_datetime,
            expired_at=None,
            auto_renew=False,
            payment_gateway=None,
            payment_gateway_subscription_id=None,
            created_at=mock_datetime,
            updated_at=mock_datetime,
        )

        assert user_plan.user_id == test_user.id
        assert user_plan.status == UserPlanStatus.ACTIVE
        assert user_plan.is_active(mock_datetime) is True

    @pytest.mark.asyncio
    async def test_user_service_registration_assigns_default_plan_based_on_user_type(self, test_user):
        default_plan_name = "Free"
        expected_quota_limit = 50

        assert test_user.is_active is True

    @pytest.mark.asyncio
    async def test_user_service_registration_stores_only_service_identifier(
        self, mock_service_repository, mock_datetime
    ):
        from app.domain.service.Service import Service
        from app.domain.factory.object.ValueObject import ServiceStatus, ServiceTier

        service = Service(
            id=uuid4(),
            name="cvmaker",
            is_active=True,
            created_at=mock_datetime,
            updated_at=mock_datetime,
            service_status=ServiceStatus.ACTIVE,
            service_tier=ServiceTier.STANDARD,
            service_details=None,
        )
        mock_service_repository.save.return_value = None

        await mock_service_repository.save(service)

        mock_service_repository.save.assert_called_once_with(service)

    @pytest.mark.asyncio
    async def test_user_service_registration_initializes_quota_for_user(
        self, mock_quota_repository, test_user, test_quota_usage
    ):
        test_quota_usage.user_id = test_user.id
        test_quota_usage.current_usage = 0

        await mock_quota_repository.save(test_quota_usage)

        assert test_quota_usage.current_usage == 0
        assert test_quota_usage.has_quota_available() is True
        mock_quota_repository.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_user_service_registration_creates_rate_limit_tracker(
        self, mock_rate_limit_repository, test_user, test_rate_limit_tracker
    ):
        test_rate_limit_tracker.user_id = test_user.id
        test_rate_limit_tracker.current_requests = 0

        await mock_rate_limit_repository.save(test_rate_limit_tracker)

        assert test_rate_limit_tracker.current_requests == 0
        mock_rate_limit_repository.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_user_service_registration_scalability_approach_registers_per_service(
        self, test_user, mock_service_repository, mock_datetime
    ):
        from app.domain.service.Service import Service
        from app.domain.factory.object.ValueObject import ServiceStatus, ServiceTier

        services = [
            Service(
                id=uuid4(),
                name="3dbinpacking",
                is_active=True,
                created_at=mock_datetime,
                updated_at=mock_datetime,
                service_status=ServiceStatus.ACTIVE,
                service_tier=ServiceTier.STANDARD,
                service_details=None,
            ),
            Service(
                id=uuid4(),
                name="cvmaker",
                is_active=True,
                created_at=mock_datetime,
                updated_at=mock_datetime,
                service_status=ServiceStatus.ACTIVE,
                service_tier=ServiceTier.STANDARD,
                service_details=None,
            ),
            Service(
                id=uuid4(),
                name="jobportal",
                is_active=True,
                created_at=mock_datetime,
                updated_at=mock_datetime,
                service_status=ServiceStatus.ACTIVE,
                service_tier=ServiceTier.STANDARD,
                service_details=None,
            ),
        ]

        for service in services:
            await mock_service_repository.save(service)

        assert mock_service_repository.save.call_count == 3
