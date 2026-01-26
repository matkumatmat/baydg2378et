import asyncio
from contextlib import suppress
from datetime import datetime
from uuid import UUID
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
from app.application.utils.DateTime import DateTimeProtocol
from app.application.user.notification.INotificationService import INotificationService
from app.application.user.notification.NotificationDTO import SendOtpEmailRequestDTO, SendOtpSmsRequestDTO

class OtpService(IOtpManagement):
    def __init__(
        self,
        storage: IOtpStorage,
        repository: IOtpCodeRepository,
        factory: OtpCodeFactory,
        limiter: OtpRateLimiter,
        datetime_utils: DateTimeProtocol,
        notification_service: INotificationService
    ):
        self._storage = storage
        self._repository = repository
        self._factory = factory
        self._limiter = limiter
        self._datetime = datetime_utils
        self._notification = notification_service

    async def send_otp(self, request: SendOtpRequestDTO) -> OtpResponseDTO:
        # Rate limiting
        identifier = request.device_fingerprint or request.ip_address or "unknown"
        await self._limiter.check_rate_limit(
            identifier=identifier,
            operation=OtpOperation.SEND
        )
        
        # Validate provider type and purpose
        try:
            delivery_method = OtpDeliveryMethod(request.provider_type.lower())
            purpose = OtpPurpose(request.purpose.lower())
        except ValueError:
            raise ValueError(f"Invalid provider type or purpose")
        
        # Generate OTP
        current_time = self._datetime.now_utc()
        otp_entity, raw_code = await asyncio.to_thread(
            self._factory.create,
            user_id=request.user_id,
            delivery_target=request.provider_value,
            delivery_method=delivery_method,
            purpose=purpose,
            current_time=current_time
        )
        
        # If session_id is provided, use it
        if request.session_id:
            otp_entity.id = request.session_id

        # Store in Redis (cache)
        ttl_seconds = int((otp_entity.expired_at - current_time).total_seconds())
        saved = await self._storage.store_otp(
            session_id=otp_entity.id,
            otp_code=raw_code,
            provider_type=request.provider_type,
            provider_value=request.provider_value,
            expires_at=otp_entity.expired_at,
            ttl_seconds=ttl_seconds
        )
        
        if not saved:
            raise RuntimeError("Failed to store OTP in cache")
        
        # Save to database (persistent, optional)
        with suppress(Exception):
            await self._repository.save(otp_entity)

        # Send Notification
        expiry_minutes = int(ttl_seconds / 60)
        if delivery_method == OtpDeliveryMethod.EMAIL:
            await self._notification.send_otp_email(
                SendOtpEmailRequestDTO(
                    recipient=request.provider_value,
                    otp_code=raw_code,
                    purpose=purpose.value,
                    expires_in_minutes=expiry_minutes if expiry_minutes > 0 else 1
                )
            )
        elif delivery_method == OtpDeliveryMethod.SMS:
            await self._notification.send_otp_sms(
                SendOtpSmsRequestDTO(
                    recipient=request.provider_value,
                    otp_code=raw_code,
                    purpose=purpose.value,
                    expires_in_minutes=expiry_minutes if expiry_minutes > 0 else 1
                )
            )
        # Add WhatsApp support if needed
        
        return OtpResponseDTO(
            session_id=otp_entity.id,
            provider_type=otp_entity.delivery_method.value,
            expires_at=otp_entity.expired_at,
            retry_count=0,
            max_retry_allowed=self._factory.otp_policy.get_max_retries()
        )
    
    async def validate_otp(self, request: ValidateOtpRequestDTO) -> OtpValidationResultDTO:
        # Rate limiting
        identifier = request.device_fingerprint or "unknown"
        await self._limiter.check_rate_limit(
            identifier=identifier,
            operation=OtpOperation.VALIDATE
        )
        
        # Check in Redis
        stored_data = await self._storage.get_otp(request.session_id)
        if not stored_data:
            return OtpValidationResultDTO(
                is_valid=False,
                session_id=request.session_id,
                error_message="OTP session not found or expired"
            )
        
        # Validate OTP code
        is_valid = await self._storage.validate_otp(
            session_id=request.session_id,
            otp_code=request.otp_code
        )
        
        if not is_valid:
            # Increment retry count
            current_retry = await self._storage.increment_otp_retry(request.session_id)
            max_retry = self._factory.otp_policy.get_max_retries()
            
            if current_retry >= max_retry:
                await self._storage.delete_otp(request.session_id)
                return OtpValidationResultDTO(
                    is_valid=False,
                    session_id=request.session_id,
                    error_message="Maximum retry attempts exceeded"
                )
            
            return OtpValidationResultDTO(
                is_valid=False,
                session_id=request.session_id,
                error_message=f"Invalid OTP code ({current_retry}/{max_retry} attempts)"
            )
        
        # Mark OTP as used
        await self._storage.mark_otp_used(request.session_id)

        # Reset Rate Limit for Validation on Success
        # This allows the user (same IP) to proceed to next steps (e.g. Login after Register)
        # without being blocked by the counter accumulated during this step.
        with suppress(Exception):
            await self._limiter.reset_rate_limit(identifier, OtpOperation.VALIDATE)
        
        # Update database (optional)
        with suppress(Exception):
            otp_entity = await self._repository.find_by_id(request.session_id)
            if otp_entity:
                otp_entity.mark_used(self._datetime.now_utc())
                await self._repository.save(otp_entity)
        
        return OtpValidationResultDTO(
            is_valid=True,
            session_id=request.session_id,
            user_data={
                "provider_value": stored_data.get("provider_value"),
                "provider_type": stored_data.get("provider_type")
            }
        )
    
    async def resend_otp(self, request: ResendOtpRequestDTO) -> OtpResponseDTO:
        # Rate limiting
        identifier = str(request.session_id)
        await self._limiter.check_rate_limit(
            identifier=identifier,
            operation=OtpOperation.RESEND
        )
        
        # Get existing session data
        stored_data = await self._storage.get_otp(request.session_id)
        if not stored_data:
            raise ValueError("Session expired. Please request new OTP.")
        
        # Generate new OTP
        current_time = self._datetime.now_utc()
        
        try:
            delivery_method = OtpDeliveryMethod(stored_data.get("provider_type").lower())
            purpose = OtpPurpose.VERIFICATION  # Default purpose
        except ValueError:
            raise ValueError("Corrupted session data")
        
        # Create new OTP with same session ID
        otp_entity, raw_code = await asyncio.to_thread(
            self._factory.create,
            user_id=None,
            delivery_target=stored_data.get("provider_value"),
            delivery_method=delivery_method,
            purpose=purpose,
            current_time=current_time
        )
        
        # Keep the same session ID for resend
        otp_entity.id = request.session_id
        
        # Update Redis
        ttl_seconds = int((otp_entity.expired_at - current_time).total_seconds())
        await self._storage.reset_otp(
            session_id=request.session_id,
            new_otp_code=raw_code,
            expires_at=otp_entity.expired_at,
            ttl_seconds=ttl_seconds
        )
        
        # Update database
        with suppress(Exception):
            existing = await self._repository.find_by_id(request.session_id)
            if existing:
                existing.code_hash = otp_entity.code_hash
                existing.expired_at = otp_entity.expired_at
                existing.updated_at = current_time
                await self._repository.save(existing)
            else:
                await self._repository.save(otp_entity)
        
        # Send Notification
        expiry_minutes = int(ttl_seconds / 60)
        if delivery_method == OtpDeliveryMethod.EMAIL:
            await self._notification.send_otp_email(
                SendOtpEmailRequestDTO(
                    recipient=stored_data.get("provider_value"),
                    otp_code=raw_code,
                    purpose=purpose.value,
                    expires_in_minutes=expiry_minutes if expiry_minutes > 0 else 1
                )
            )
        elif delivery_method == OtpDeliveryMethod.SMS:
            await self._notification.send_otp_sms(
                SendOtpSmsRequestDTO(
                    recipient=stored_data.get("provider_value"),
                    otp_code=raw_code,
                    purpose=purpose.value,
                    expires_in_minutes=expiry_minutes if expiry_minutes > 0 else 1
                )
            )

        return OtpResponseDTO(
            session_id=request.session_id,
            provider_type=otp_entity.delivery_method.value,
            expires_at=otp_entity.expired_at,
            retry_count=0,
            max_retry_allowed=self._factory.otp_policy.get_max_retries()
        )
    
    async def check_rate_limit(self, device_fingerprint: str, time_window_seconds: int = 3600) -> bool:
        # Delegate to limiter
        try:
            await self._limiter.check_rate_limit(
                identifier=device_fingerprint,
                operation=OtpOperation.SEND
            )
            return True
        except Exception:
            return False
    
    async def cleanup_expired_otps(self) -> int:
        # This is a placeholder - real implementation would scan Redis/Database
        # For Redis, expired keys are automatically deleted by TTL
        # For Database, you'd need a scheduled job
        return 0