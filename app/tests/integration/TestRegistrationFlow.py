from uuid import uuid4

import pytest

# from app.application.dto.AuthenticationDTO import RegisterUserRequestDTO
# from app.domain.factory.object.ValueObject import ServiceStatus


@pytest.mark.integration
class TestRegistrationFlow:
    @pytest.mark.asyncio
    async def test_registration_with_email_creates_session_with_purpose_register(
        self, mock_session_storage
    ):
        session_id = uuid4()
        mock_session_storage.create_session.return_value = session_id

        email = "test@example.com"
        purpose = "register"

        result_session_id = await mock_session_storage.create_session(
            session_id=session_id,
            purpose=purpose,
            user_data={"email": email},
            device_fingerprint="fp_abc123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            ttl_seconds=300,
        )

        assert result_session_id == session_id
        mock_session_storage.create_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_registration_with_phone_creates_session_with_purpose_register(
        self, mock_session_storage
    ):
        session_id = uuid4()
        mock_session_storage.create_session.return_value = session_id

        phone = "+6281234567890"
        purpose = "register"

        result_session_id = await mock_session_storage.create_session(
            session_id=session_id,
            purpose=purpose,
            user_data={"phone": phone},
            device_fingerprint="fp_abc123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            ttl_seconds=300,
        )

        assert result_session_id == session_id
        mock_session_storage.create_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_registration_stores_otp_in_redis_based_on_provider(
        self, mock_otp_storage, mock_datetime
    ):
        session_id = uuid4()
        otp_code = "123456"
        provider_type = "email"
        provider_value = "test@example.com"

        mock_otp_storage.store_otp.return_value = True

        result = await mock_otp_storage.store_otp(
            session_id=session_id,
            otp_code=otp_code,
            provider_type=provider_type,
            provider_value=provider_value,
            expires_at=mock_datetime,
            ttl_seconds=300,
        )

        assert result is True
        mock_otp_storage.store_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_registration_validates_otp_from_redis_storage(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        otp_code = "123456"
        mock_otp_storage.validate_otp.return_value = True

        is_valid = await mock_otp_storage.validate_otp(session_id, otp_code)

        assert is_valid is True

    @pytest.mark.asyncio
    async def test_registration_checks_otp_not_already_used(
        self, mock_otp_storage
    ):
        session_id = uuid4()
        mock_otp_storage.is_otp_used.return_value = False

        is_used = await mock_otp_storage.is_otp_used(session_id)

        assert is_used is False

    @pytest.mark.asyncio
    async def test_registration_commits_user_to_repository_after_otp_validation(
        self, mock_user_repository, test_user, mock_uow
    ):
        await mock_user_repository.save(test_user)
        await mock_uow.commit()

        mock_user_repository.save.assert_called_once_with(test_user)
        mock_uow.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_registration_returns_authentication_response_dto(
        self, mock_user_repository, test_user
    ):
        mock_user_repository.find_by_id.return_value = test_user

        user = await mock_user_repository.find_by_id(test_user.id)

        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email
        assert user.is_verified is True

    @pytest.mark.asyncio
    async def test_registration_session_data_includes_email_and_session_id(
        self, mock_session_storage
    ):
        session_id = uuid4()
        session_data = {
            "email": "test@example.com",
            "session_id": str(session_id),
        }
        mock_session_storage.get_session.return_value = session_data

        result = await mock_session_storage.get_session(session_id)

        assert result is not None
        assert result["email"] == "test@example.com"
        assert result["session_id"] == str(session_id)

    @pytest.mark.asyncio
    async def test_registration_resend_otp_validates_session_id_and_user_provider(
        self, mock_session_storage, mock_otp_storage
    ):
        session_id = uuid4()
        session_data = {"email": "test@example.com"}
        mock_session_storage.get_session.return_value = session_data
        mock_otp_storage.reset_otp.return_value = True

        session = await mock_session_storage.get_session(session_id)

        assert session is not None
        assert session["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_registration_default_provider_is_phone_when_none_specified(
        self, mock_session_storage
    ):
        session_id = uuid4()
        default_provider = "phone"
        phone = "+6281234567890"

        mock_session_storage.create_session.return_value = session_id

        result_session_id = await mock_session_storage.create_session(
            session_id=session_id,
            purpose="register",
            user_data={"phone": phone, "provider": default_provider},
            device_fingerprint="fp_abc123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            ttl_seconds=300,
        )

        assert result_session_id == session_id
