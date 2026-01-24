from contextlib import suppress

from app.application.user.otp.OtpDTO import (
    SendOtpRequestDTO,
    ValidateOtpRequestDTO,
    OtpValidationResultDTO,
    ResendOtpRequestDTO,
    OtpResponseDTO
)
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.otp.IOtpStorage import IOtpStorage
from app.application.user.otp.IOtpCodeRepository import IOtpCodeRepository
from app.application.user.otp.OtpCodeFactory import OtpCodeFactory
from app.application.user.otp.OtpRateLimiter import OtpRateLimiter
from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose, OtpOperation
from app.application.utils.DateTime import DateTimeConverter

class OtpService(IOtpManagement):
    def __init__(
        self,
        storage: IOtpStorage,
        repository: IOtpCodeRepository,
        factory: OtpCodeFactory,
        limiter: OtpRateLimiter,
    ):
        self._storage = storage
        self._repository = repository
        self._factory = factory
        self._limiter = limiter

    async def send_otp(
            self,
            request: SendOtpRequestDTO
        ) -> OtpResponseDTO:
        identifier = request.device_fingerprint or request.ip_address or "unknown"
        await self._limiter.check_rate_limit(
            identifier=identifier,
            operation=OtpOperation.SEND
            )
        try:
            delivery_method = OtpDeliveryMethod(request.provider_type.lower())
            purpose = OtpPurpose(request.purpose.lower())
        except ValueError:
            raise ValueError(f"Invalid provider type '{request.provider_type}' or purpose '{request.purpose}'")

        current_time = DateTimeConverter().now_utc()
        otp_entity, raw_code = self._factory.create(
            user_id=None,
            delivery_target=request.provider_value,
            delivery_method=delivery_method,
            purpose=purpose,
            current_time=current_time
        )
        ttl_seconds = int((otp_entity.expired_at - current_time).total_seconds())

        saved_to_redis = await self._storage.store_otp(
            session_id=otp_entity.id,
            otp_code=raw_code,
            provider_type=request.provider_type,
            provider_value=request.provider_value,
            expires_at=otp_entity.expired_at,
            ttl_seconds=ttl_seconds
        )

        if not saved_to_redis:
            raise RuntimeError("Failed to store OTP session in Redis")

        with suppress(Exception):
            await self._repository.save(otp_entity)

        return OtpResponseDTO(
            session_id=otp_entity.id,
            provider_type=otp_entity.delivery_method.value,
            expires_at=otp_entity.expired_at,
            retry_count=0,
            max_retry = self._factory.otp_policy.get_max_retries()
        )
    

    async def validate_otp(self, request: ValidateOtpRequestDTO) -> OtpValidationResultDTO:
        identifier = request.device_fingerprint or "unknown"
        await self._limiter.check_rate_limit(identifier=identifier, operation=OtpOperation.VALIDATE)
        stored_session = await self._storage.get_otp(request.session_id)
        if not stored_session:
            return OtpValidationResultDTO(
                is_valid=False,
                session_id=request.session_id,
                error_message="OTP session not found"
            )
        is_code_match = await self._storage.validate_otp(
            session_id=request.session_id,
            otp_code=request.otp_code
        )
        if not is_code_match:
            current_retry = await self._storage.increment_otp_retry(request.session_id)
            max_retry = self._factory.otp_policy.get_max_retries()
            if current_retry >= max_retry:
                await self._storage.delete_otp(request.session_id)
                return OtpValidationResultDTO(
                    is_valid=False,
                    session_id=request.session_id,
                    error_message="max retry exceeded"
                )
            return OtpValidationResultDTO(
                is_valid=False,
                session_id=request.session_id,
                error_message=f"invalid otp code{current_retry}/{max_retry} attempts"
            )
        await self._storage.mark_otp_used(request.session_id)

        with suppress(Exception):
            otp_entity = await self._repository.find_by_id(request.session_id)
            if otp_entity:
                otp_entity.mark_used(DateTimeConverter().now_utc())
                await self._repository.save(otp_entity)

        return OtpValidationResultDTO(
            is_valid=True,
            session_id=request.session_id,
            user_data={
                "provider_value": stored_session.get("provider_value"),
                "provider_type": stored_session.get("provider_type"),
                "purpose": stored_session.get("purpose")
            }
        )

    async def resend_otp(self, request: ResendOtpRequestDTO) -> OtpResponseDTO:
        identifier = str(request.session_id)
        await self._limiter.check_rate_limit(identifier=identifier, operation=OtpOperation.RESEND)
        stored_session = await self._storage.get_otp(request.session_id)
        if not stored_session:
            raise ValueError("Session expired. Please request new OTP.")
        try:
            delivery_method = OtpDeliveryMethod(stored_session.get("provider_type"))
            purpose = OtpPurpose(stored_session.get("purpose"))
        except ValueError:
             raise ValueError("Corrupted session data")

        current_time = DateTimeConverter().now_utc()
        otp_entity, raw_code = self._factory.create(
            user_id=None,
            delivery_target=stored_session.get("provider_value"),
            delivery_method=delivery_method,
            purpose=purpose,
            current_time=current_time
        )

        otp_entity.id = request.session_id

        ttl_seconds = int((otp_entity.expired_at - current_time).total_seconds())
        await self._storage.store_otp(
            session_id=request.session_id,
            otp_code=raw_code,
            provider_type=stored_session.get("provider_type"),
            provider_value=stored_session.get("provider_value"),
            expires_at=otp_entity.expired_at,
            ttl_seconds=ttl_seconds
        )

        with suppress(Exception):
            existing_entity = await self._repository.find_by_id(request.session_id)
            if existing_entity:
                existing_entity.code_hash = otp_entity.code_hash
                existing_entity.expired_at = otp_entity.expired_at
                existing_entity.updated_at = current_time
                await self._repository.save(existing_entity)
            else:
                await self._repository.save(otp_entity)

        return OtpResponseDTO(
            session_id=request.session_id,
            provider_type=otp_entity.delivery_method.value,
            expires_at=otp_entity.expired_at,
            retry_count=0,
            max_retry_allowed=self._factory.otp_policy.get_max_retries()
        )

    async def check_rate_limit(self, device_fingerprint: str, time_window_seconds: int = 3600) -> bool:
            return True

    async def cleanup_expired_otps(self) -> int:
            return 0