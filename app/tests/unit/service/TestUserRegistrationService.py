import pytest
from unittest.mock import Mock, AsyncMock, patch
from uuid import uuid4
from datetime import datetime, timezone

# Import Service
from app.application.authentication.register.UserRegistrationService import UserRegistrationService

# Import DTOs & Dependencies
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO, OtpValidationResultDTO
from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import OtpPurpose

# Import Ports & Utils
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.port.output.IUserRepository import IUserRepository
from app.application.utils.Cryptography import ISalter

@pytest.mark.asyncio
class TestUserRegistrationService:

    @pytest.fixture
    def mock_repo(self):
        # FIX: Ganti jadi AsyncMock karena Service sekarang pake 'await'
        repo = AsyncMock(spec=IUserRepository)
        # Setup default return value
        repo.find_by_email.return_value = None
        repo.find_by_phone.return_value = None
        return repo

    @pytest.fixture
    def mock_otp_service(self):
        return AsyncMock(spec=IOtpManagement)

    @pytest.fixture
    def mock_hasher(self):
        hasher = Mock(spec=ISalter)
        hasher.hash_password.return_value = "hashed_secret_password"
        return hasher

    @pytest.fixture
    def service(self, mock_repo, mock_otp_service, mock_hasher):
        return UserRegistrationService(mock_repo, mock_otp_service, mock_hasher)

    async def test_execute_success(self, service, mock_repo, mock_otp_service, mock_hasher):
        request_dto = RegisterUserRequestDTO(
            username="kayez",
            email="kayez@test.com",
            phone="08123456789",
            region="ID",
            company="Logistics",
            password="password123",
            device_fingerprint="android_id_123",
            ip_address="127.0.0.1"
        )

        mock_repo.find_by_email.return_value = None
        mock_repo.find_by_phone.return_value = None

        fixed_uuid = uuid4()
        fixed_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        with patch("app.application.service.UserRegistrationService.UuidGenerator") as MockUuidGen, \
             patch("app.application.service.UserRegistrationService.DateTimeConverter") as MockDateTime:
            
            MockUuidGen.return_value.generate.return_value = fixed_uuid
            MockDateTime.now_utc.return_value = fixed_time

            result_id = await service.execute(request_dto)

        assert result_id == fixed_uuid
        # Cek mock_repo.save dipanggil dengan await (assert_awaited_once)
        mock_repo.save.assert_awaited_once()

    async def test_execute_fail_duplicate_email(self, service, mock_repo):
        request_dto = RegisterUserRequestDTO(
            username="kayez",
            email="exist@test.com",
            password="password123",
            phone="08123456789", # Isi phone dummy
            device_fingerprint="test"
        )

        # Mock Email SUDAH ADA
        mock_repo.find_by_email.return_value = Mock(spec=User)
        mock_repo.find_by_phone.return_value = None

        with pytest.raises(ValueError, match="Email already registered"):
            await service.execute(request_dto)
        
        mock_repo.save.assert_not_called()

    async def test_execute_fail_duplicate_phone(self, service, mock_repo):
        request_dto = RegisterUserRequestDTO(
            username="kayez",
            email="test@test.com", 
            phone="08123456789",
            password="password123",
            device_fingerprint="test"
        )

        # FIX: Mock Email AMAN (None) biar gak error duluan
        mock_repo.find_by_email.return_value = None
        # Mock Phone SUDAH ADA
        mock_repo.find_by_phone.return_value = Mock(spec=User)

        with pytest.raises(ValueError, match="Phone already registered"):
            await service.execute(request_dto)

        mock_repo.save.assert_not_called()

# --- TEST BARU: VERIFY REGISTRATION SUCCESS ---
    async def test_verify_registration_success(self, service, mock_repo, mock_otp_service):
        user_id = uuid4()
        session_id = uuid4()
        otp_code = "123456"
        fixed_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        # 1. Mock OTP Valid
        mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(
            is_valid=True,
            session_id=session_id
        )

        # 2. Mock User Ditemukan (Kondisi awal: Inactive & Unverified)
        user_mock = Mock(spec=User)
        user_mock.is_verified = False
        user_mock.is_active = False
        mock_repo.find_by_id.return_value = user_mock

        # 3. Patch DateTime
        with patch("app.application.service.UserRegistrationService.DateTimeConverter.now_utc") as mock_now:
            mock_now.return_value = fixed_time

            # 4. Act
            await service.verify_registration(user_id, session_id, otp_code)

        # 5. Assert
        # Cek OTP Service dipanggil
        mock_otp_service.validate_otp.assert_awaited_once()
        call_args = mock_otp_service.validate_otp.call_args[0][0]
        assert isinstance(call_args, ValidateOtpRequestDTO)
        assert call_args.otp_code == "123456"

        # Cek Logic Domain dipanggil
        user_mock.mark_verified.assert_called_once_with(fixed_time)
        user_mock.mark_active.assert_called_once_with(fixed_time)
        
        # Cek Repository Update dipanggil
        mock_repo.update.assert_awaited_once_with(user_mock)

    # --- TEST BARU: VERIFY FAIL - INVALID OTP ---
    async def test_verify_registration_invalid_otp(self, service, mock_repo, mock_otp_service):
        # Mock OTP Invalid
        mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(
            is_valid=False,
            session_id=uuid4(),
            error_message="Wrong Code"
        )

        with pytest.raises(ValueError, match="Wrong Code"):
            await service.verify_registration(uuid4(), uuid4(), "000000")
        
        # Pastikan gak nyentuh DB user sama sekali
        mock_repo.find_by_id.assert_not_called()
        mock_repo.update.assert_not_called()

    # --- TEST BARU: VERIFY FAIL - USER NOT FOUND ---
    async def test_verify_registration_user_not_found(self, service, mock_repo, mock_otp_service):
        # Mock OTP Valid
        mock_otp_service.validate_otp.return_value = OtpValidationResultDTO(is_valid=True, session_id=uuid4())

        # Mock User Gak Ketemu
        mock_repo.find_by_id.return_value = None

        with pytest.raises(ValueError, match="User not found"):
            await service.verify_registration(uuid4(), uuid4(), "123456")

        # Pastikan gak manggil update
        mock_repo.update.assert_not_called()

