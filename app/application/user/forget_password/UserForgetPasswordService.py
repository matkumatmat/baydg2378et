import asyncio
import structlog
from uuid import UUID
from datetime import timedelta
from fastapi import BackgroundTasks

from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeProtocol
from app.application.utils.UuidGenerator import UuidGeneratorProtocol

from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.otp.OtpBackgroundService import send_otp_background_task
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.repository.IUserRepository import IUserRepository

from app.application.user.forget_password.ForgetPasswordDTO import (
    ForgetPasswordRequestDTO,
    VerifyForgetPasswordOtpDTO,
    ResetPasswordRequestDTO
)
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO

from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import OtpPurpose, SessionType, SessionStatus
from app.config.database.UnitOfWork import IUnitOfWork
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies

logger = structlog.get_logger()

class UserForgetPasswordService:
    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,
        otp_service: IOtpManagement,
        password_hasher: ISalter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_utils: DateTimeProtocol,
        uow: IUnitOfWork,
    ):
        self._user_repository = user_repository
        self._session_repository = session_repository
        self._otp_service = otp_service
        self._password_hasher = password_hasher
        self._uuid_generator = uuid_generator
        self._datetime_utils = datetime_utils
        self._uow = uow

    async def initiate_forget_password(
        self,
        request: ForgetPasswordRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies"
    ) -> tuple[UUID, UUID]: # (user_id, session_id)
        """
        Initiates the forget password process by generating a session and sending an OTP.
        """
        logger.info("Initiating forget password request", email=request.email, phone=request.phone)
        async with self._uow:
            user = None
            if request.email:
                user = await self._user_repository.find_by_email(request.email)
            elif request.phone:
                user = await self._user_repository.find_by_phone(request.phone)

            if not user:
                # Security: To prevent enumeration, we might want to delay and return fake success.
                # But for this task, we will raise error as per prompt "add features for existing user".
                logger.warning("User not found for forget password request", email=request.email, phone=request.phone)
                raise ValueError("User not found")

            now = self._datetime_utils.now_utc()

            # Create Session
            session_id = self._uuid_generator.generate()
            session_expires_at = self._datetime_utils.add_timedelta(now, timedelta(minutes=15))

            provider_type = "email" if request.email else "phone"
            provider_value = request.email if request.email else request.phone

            session_domain = SessionDomain(
                id=session_id,
                created_at=now,
                expired_at=session_expires_at,
                session_type=SessionType.REQUEST,
                status=SessionStatus.ACTIVE,
                identifier=request.device_fingerprint or "unknown",
                ip_address=request.ip_address,
                user_id=user.id,
                payload={
                    "provider_type": provider_type,
                    "provider_value": provider_value,
                    "purpose": OtpPurpose.PASSWORD_RESET.value,
                    "verified": False
                }
            )

            await self._session_repository.save(session_domain)

            # Prepare OTP
            otp_request = SendOtpRequestDTO(
                provider_type=provider_type,
                provider_value=provider_value,
                purpose=OtpPurpose.PASSWORD_RESET.value,
                device_fingerprint=request.device_fingerprint,
                ip_address=request.ip_address,
                user_agent=None,
                user_id=user.id,
                session_id=session_id
            )

            await self._uow.commit()

        # Send OTP in background
        logger.info("Scheduling OTP send in background", session_id=str(session_id))
        background_tasks.add_task(send_otp_background_task, deps, otp_request)

        return user.id, session_id

    async def verify_otp(
        self,
        request: VerifyForgetPasswordOtpDTO
    ) -> None:
        """
        Verifies the OTP provided by the user for the forget password session.
        """
        logger.info("Verifying OTP for forget password", session_id=str(request.session_id))

        # Validate OTP
        otp_validation_req = ValidateOtpRequestDTO(
            session_id=request.session_id,
            otp_code=request.otp_code,
            device_fingerprint=request.device_fingerprint
        )

        result = await self._otp_service.validate_otp(otp_validation_req)

        if not result.is_valid:
            logger.warning("Invalid OTP provided", session_id=str(request.session_id), error=result.error_message)
            raise ValueError(result.error_message or "Invalid OTP")

        # Update Session to mark verified
        async with self._uow:
            session = await self._session_repository.get_by_id(request.session_id)
            if not session:
                logger.error("Session not found during OTP verification", session_id=str(request.session_id))
                raise ValueError("Session not found")

            if session.status != SessionStatus.ACTIVE:
                logger.warning("Session is not active during OTP verification", session_id=str(request.session_id), status=session.status)
                raise ValueError("Session is not active")

            # Mark verified
            if not session.payload:
                session.payload = {}
            session.payload["verified"] = True

            await self._session_repository.save(session)
            await self._uow.commit()

        logger.info("OTP verified successfully", session_id=str(request.session_id))

    async def reset_password(
        self,
        request: ResetPasswordRequestDTO
    ) -> None:
        """
        Resets the user's password using the verified session.
        Performance Optimization: Password hashing is offloaded to a thread pool using asyncio.to_thread.
        """
        logger.info("Resetting password", session_id=str(request.session_id))

        async with self._uow:
            session = await self._session_repository.get_by_id(request.session_id)
            if not session:
                logger.error("Session not found during password reset", session_id=str(request.session_id))
                raise ValueError("Session not found")

            if session.status != SessionStatus.ACTIVE:
                logger.warning("Session is not active during password reset", session_id=str(request.session_id), status=session.status)
                raise ValueError("Session is not active")

            # Check verification
            if not session.payload or not session.payload.get("verified"):
                logger.warning("OTP verification required before password reset", session_id=str(request.session_id))
                raise ValueError("OTP verification required before password reset")

            user_id = session.user_id
            user = await self._user_repository.find_by_id(user_id)

            if not user:
                logger.error("User associated with session not found", session_id=str(request.session_id), user_id=str(user_id))
                raise ValueError("User associated with session not found")

            # OPTIMIZATION: Async password hashing
            # CPU-intensive operation offloaded to thread to prevent blocking event loop
            start_hash = asyncio.get_running_loop().time()
            hashed_password = await asyncio.to_thread(
                self._password_hasher.hash_password,
                request.new_password.get_secret_value()
            )
            hash_duration = asyncio.get_running_loop().time() - start_hash
            logger.info("Password hashed successfully", duration_seconds=hash_duration)

            user.update_password(hashed_password)

            # Revoke session after successful reset
            session.status = SessionStatus.REVOKED
            session.revoked_at = self._datetime_utils.now_utc()

            await self._session_repository.save(session)

            if hasattr(self._user_repository, 'update'):
                await self._user_repository.update(user)
            else:
                await self._user_repository.save(user)

            await self._uow.commit()

        logger.info("Password reset successful", user_id=str(user.id))
