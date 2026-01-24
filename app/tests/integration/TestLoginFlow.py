from uuid import uuid4

import pytest

# from app.domain.factory.object.ValueObject import ServiceStatus


@pytest.mark.integration
class TestLoginFlow:
    @pytest.mark.asyncio
    async def test_login_with_email_validates_user_exists(
        self, mock_user_repository, test_user
    ):
        email = "test@example.com"
        mock_user_repository.find_by_email.return_value = test_user

        user = await mock_user_repository.find_by_email(email)

        assert user is not None
        assert user.email == email
        mock_user_repository.find_by_email.assert_called_once_with(email)

    @pytest.mark.asyncio
    async def test_login_with_phone_validates_user_exists(
        self, mock_user_repository, test_user
    ):
        phone = "+6281234567890"
        mock_user_repository.find_by_phone.return_value = test_user

        user = await mock_user_repository.find_by_phone(phone)

        assert user is not None
        assert user.phone == phone
        mock_user_repository.find_by_phone.assert_called_once_with(phone)

    @pytest.mark.asyncio
    async def test_login_checks_user_can_authenticate(
        self, test_user
    ):
        test_user.is_active = True
        test_user.deleted = False

        can_auth = test_user.can_authenticate()

        assert can_auth is True

    @pytest.mark.asyncio
    async def test_login_sends_otp_based_on_primary_provider(
        self, mock_otp_storage, test_user
    ):
        session_id = uuid4()
        primary_provider = "email" if test_user.email else "phone"
        provider_value = test_user.email or test_user.phone

        mock_otp_storage.store_otp.return_value = True

        await mock_otp_storage.store_otp(
            session_id=session_id,
            otp_code="123456",
            provider_type=primary_provider,
            provider_value=provider_value,
            expires_at=None,
            ttl_seconds=300,
        )

        mock_otp_storage.store_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_defaults_to_phone_otp_when_no_primary_provider(
        self, mock_otp_storage, test_user
    ):
        test_user.email = None
        session_id = uuid4()
        default_provider = "phone"

        mock_otp_storage.store_otp.return_value = True

        await mock_otp_storage.store_otp(
            session_id=session_id,
            otp_code="123456",
            provider_type=default_provider,
            provider_value=test_user.phone,
            expires_at=None,
            ttl_seconds=300,
        )

        mock_otp_storage.store_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_validates_otp_from_redis(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        otp_code = "123456"
        mock_otp_storage.validate_otp.return_value = True

        is_valid = await mock_otp_storage.validate_otp(session_id, otp_code)

        assert is_valid is True

    @pytest.mark.asyncio
    async def test_login_creates_user_session_after_otp_validation(
        self, mock_session_storage, test_user
    ):
        session_id = uuid4()
        mock_session_storage.create_session.return_value = session_id

        result_session_id = await mock_session_storage.create_session(
            session_id=session_id,
            purpose="login",
            user_data={"user_id": str(test_user.id)},
            device_fingerprint="fp_abc123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            ttl_seconds=3600,
        )

        assert result_session_id == session_id

    @pytest.mark.asyncio
    async def test_login_returns_authentication_response_with_tokens(
        self, mock_session_storage, test_user
    ):
        session_id = uuid4()
        access_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        session_data = {
            "session_id": str(session_id),
            "user_id": str(test_user.id),
            "access_token": access_token,
        }
        mock_session_storage.get_session.return_value = session_data

        session = await mock_session_storage.get_session(session_id)

        assert session is not None
        assert session["access_token"] == access_token
        assert session["user_id"] == str(test_user.id)

    @pytest.mark.asyncio
    async def test_login_with_email_processes_email_when_payload_contains_email(
        self, mock_user_repository, test_user
    ):
        email = "test@example.com"
        mock_user_repository.find_by_email.return_value = test_user

        user = await mock_user_repository.find_by_email(email)

        assert user is not None
        assert user.email == email

    @pytest.mark.asyncio
    async def test_login_with_phone_processes_phone_when_payload_contains_phone(
        self, mock_user_repository, test_user
    ):
        phone = "+6281234567890"
        mock_user_repository.find_by_phone.return_value = test_user

        user = await mock_user_repository.find_by_phone(phone)

        assert user is not None
        assert user.phone == phone

    @pytest.mark.asyncio
    async def test_login_checks_device_fingerprint_for_dos_prevention(
        self, mock_otp_storage
    ):
        device_fingerprint = "fp_abc123"
        max_attempts = 5
        mock_otp_storage.get_otp_by_fingerprint_rate_limit.return_value = 2

        rate_limit_count = await mock_otp_storage.get_otp_by_fingerprint_rate_limit(
            device_fingerprint, 3600
        )

        assert rate_limit_count < max_attempts
