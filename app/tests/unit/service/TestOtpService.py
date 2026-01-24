import pytest
from unittest.mock import AsyncMock, Mock
from datetime import datetime, timedelta, timezone # <--- WAJIB IMPORT TIMEZONE

from uuid import uuid4

from app.application.user.otp.OtpDTO import (
    SendOtpRequestDTO, 
    ValidateOtpRequestDTO, 
    ResendOtpRequestDTO
)
from app.application.authorization.otp.OtpService import OtpService
from app.application.port.output.IOtpStorage import IOtpStorage
from app.application.port.output.IOtpCodeRepository import IOtpCodeRepository
from app.application.utils.OtpCodeFactory import OtpCodeFactory
from app.application.utils.OtpRateLimiter import OtpRateLimiter
from app.domain.authentication.Otp import OtpCode, OtpPolicy
from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose, OtpOperation

@pytest.mark.asyncio
class TestOtpService:
    
    @pytest.fixture
    def mock_storage(self):
        return AsyncMock(spec=IOtpStorage)

    @pytest.fixture
    def mock_repo(self):
        return AsyncMock(spec=IOtpCodeRepository)

    @pytest.fixture
    def mock_factory(self):
        factory = Mock(spec=OtpCodeFactory)
        factory.otp_policy = Mock(spec=OtpPolicy)
        factory.otp_policy.get_max_retries.return_value = 3
        return factory

    @pytest.fixture
    def mock_limiter(self):
        limiter = AsyncMock(spec=OtpRateLimiter)
        limiter.check_rate_limit.return_value = None 
        return limiter

    @pytest.fixture
    def otp_service(self, mock_storage, mock_repo, mock_factory, mock_limiter):
        return OtpService(mock_storage, mock_repo, mock_factory, mock_limiter)

    # --- TEST 1: SEND OTP ---
    async def test_send_otp_success(self, otp_service, mock_storage, mock_repo, mock_factory):
        request_dto = SendOtpRequestDTO(
            provider_type="email", provider_value="test@test.com", purpose="registration"
        )
        
        mock_entity = Mock(spec=OtpCode)
        mock_entity.id = uuid4()
        # FIX: Pake timezone.utc biar "Aware" sama kayak DateTimeConverter
        mock_entity.expired_at = datetime.now(timezone.utc) + timedelta(minutes=5)
        mock_entity.delivery_method = OtpDeliveryMethod.EMAIL
        
        mock_factory.create.return_value = (mock_entity, "123456")
        mock_storage.store_otp.return_value = True

        response = await otp_service.send_otp(request_dto)
        assert response.session_id == mock_entity.id

    # --- TEST 2: VALIDATE OTP ---
    async def test_validate_otp_success(self, otp_service, mock_storage, mock_repo):
        session_id = uuid4()
        request_dto = ValidateOtpRequestDTO(
            session_id=session_id, otp_code="123456", device_fingerprint="fp1"
        )

        mock_storage.get_otp.return_value = {
            "provider_value": "test@test.com",
            "provider_type": "email",
            "purpose": "registration"
        }
        mock_storage.validate_otp.return_value = True
        
        mock_entity = Mock(spec=OtpCode)
        mock_repo.find_by_id.return_value = mock_entity

        # ACT
        result = await otp_service.validate_otp(request_dto)

        # ASSERT
        assert result.is_valid is True
        assert result.user_data["provider_value"] == "test@test.com"
        mock_storage.mark_otp_used.assert_called_once_with(session_id)
        mock_entity.mark_used.assert_called_once() 

    async def test_validate_otp_invalid_code(self, otp_service, mock_storage):
        session_id = uuid4()
        request_dto = ValidateOtpRequestDTO(session_id=session_id, otp_code="000000")

        mock_storage.get_otp.return_value = {"provider_value": "test"}
        mock_storage.validate_otp.return_value = False
        mock_storage.increment_otp_retry.return_value = 1

        result = await otp_service.validate_otp(request_dto)

        assert result.is_valid is False
        assert "invalid otp code" in result.error_message
        mock_storage.mark_otp_used.assert_not_called() 

    # --- TEST 3: RESEND OTP ---
    async def test_resend_otp_success(self, otp_service, mock_storage, mock_factory, mock_repo):
        session_id = uuid4()
        request_dto = ResendOtpRequestDTO(session_id=session_id)

        mock_storage.get_otp.return_value = {
            "provider_value": "test@test.com",
            "provider_type": "email",
            "purpose": "registration"
        }

        mock_new_entity = Mock(spec=OtpCode)
        # FIX: Pake timezone.utc disini juga
        mock_new_entity.expired_at = datetime.now(timezone.utc) + timedelta(minutes=5)
        mock_new_entity.delivery_method = OtpDeliveryMethod.EMAIL
        mock_new_entity.code_hash = "new_hash"
        
        mock_factory.create.return_value = (mock_new_entity, "654321")

        existing_entity = Mock(spec=OtpCode)
        mock_repo.find_by_id.return_value = existing_entity

        # ACT
        response = await otp_service.resend_otp(request_dto)

        # ASSERT
        assert response.session_id == session_id
        
        call_args = mock_storage.store_otp.call_args.kwargs
        assert call_args["session_id"] == session_id
        assert call_args["otp_code"] == "654321" 
        
        assert existing_entity.code_hash == "new_hash"
        mock_repo.save.assert_called_with(existing_entity)

# ... test yang udah ada ...

    # --- TEST 4: VALIDATE OTP - MAX RETRY EXCEEDED (Biar Merah Baris 94-99 Jadi Ijo) ---
    async def test_validate_otp_max_retry_exceeded(self, otp_service, mock_storage):
        session_id = uuid4()
        request_dto = ValidateOtpRequestDTO(session_id=session_id, otp_code="000000")

        mock_storage.get_otp.return_value = {"provider_value": "test"}
        mock_storage.validate_otp.return_value = False # Kode Salah
        
        # PENTING: Mock seolah-olah ini percobaan ke-3 (Limit Max)
        mock_storage.increment_otp_retry.return_value = 3 

        result = await otp_service.validate_otp(request_dto)

        # Assert: Harus error max retry & Session dihapus
        assert result.is_valid is False
        assert "max retry exceeded" in result.error_message
        mock_storage.delete_otp.assert_called_once_with(session_id)

    # --- TEST 5: VALIDATE OTP - DB ERROR SILENT FAIL (Biar Merah Baris 111-112 Jadi Ijo) ---
    async def test_validate_otp_success_but_db_fails(self, otp_service, mock_storage, mock_repo):
        session_id = uuid4()
        request_dto = ValidateOtpRequestDTO(
            session_id=session_id, otp_code="123456"
        )

        mock_storage.get_otp.return_value = {"provider_value": "test"}
        mock_storage.validate_otp.return_value = True # Validasi Sukses
        
        # Mock DB Entity ketemu
        mock_entity = Mock(spec=OtpCode)
        mock_repo.find_by_id.return_value = mock_entity
        
        # PENTING: Bikin repository.save MELEDAK (Raise Exception)
        mock_repo.save.side_effect = Exception("DB Connection Died")

        # ACT
        result = await otp_service.validate_otp(request_dto)

        # ASSERT
        # User harus tetep dapet valid=True (karena logic-nya di try-except pass)
        assert result.is_valid is True
        
        # Pastikan mark_used di Redis kepanggil (Validasi jalan)
        mock_storage.mark_otp_used.assert_called_once()
        
        # Pastikan save dipanggil (dan meledak di dalem, tapi ketangkep except)
        mock_repo.save.assert_called_once()

# --- TEST TAMBAHAN: SESSION NOT FOUND (Biar Merah Jadi Ijo) ---
    async def test_validate_otp_session_not_found(self, otp_service, mock_storage):
        session_id = uuid4()
        request_dto = ValidateOtpRequestDTO(session_id=session_id, otp_code="123456")

        # Mock Redis balikin None (artinya session expired/gak ada)
        mock_storage.get_otp.return_value = None

        # ACT
        result = await otp_service.validate_otp(request_dto)

        # ASSERT
        assert result.is_valid is False
        assert "not found" in result.error_message        