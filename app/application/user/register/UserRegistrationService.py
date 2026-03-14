import asyncio
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import BackgroundTasks

from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeProtocol
from app.application.utils.UuidGenerator import UuidGeneratorProtocol

from app.application.user.register.IRegisterUser import IRegisterUser
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.otp.OtpBackgroundService import send_otp_background_task
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.repository.IUserRepository import IUserRepository

from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO, OtpResponseDTO
from app.application.user.session.SessionDTO import CreateOtpSessionRequestDTO

from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import OtpPurpose, SessionType, AuthProviderType, SessionStatus, UserRole
from typing import TYPE_CHECKING
from app.domain.session.SessionDomain import SessionDomain
from app.config.database.UnitOfWork import IUnitOfWork

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies

class UserRegistrationService(IRegisterUser):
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

    async def execute(
        self,
        request: RegisterUserRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies",
        correlation_id: UUID | None = None
    ) -> tuple[UUID, UUID]:  # RETURN: (user_id, session_id)
        # Validate unique constraints
        if request.email:
            existing_email = await self._user_repository.find_by_email(request.email)
            if existing_email:
                raise ValueError("Email already registered")

        if request.phone:
            existing_phone = await self._user_repository.find_by_phone(request.phone)
            if existing_phone:
                raise ValueError("Phone already registered")

        # Hash password
        hashed_password = await asyncio.to_thread(
            self._password_hasher.hash_password,
            request.password.get_secret_value()
        )

        # Create user
        now = self._datetime_utils.now_utc()
        new_user_id = self._uuid_generator.generate()

        new_user = User(
            id=new_user_id,
            username=request.username,
            email=request.email,
            phone=request.phone,
            region=request.region,
            company=request.company,
            password=hashed_password,
            is_active=False,  # User harus verifikasi OTP dulu
            actived_at=None,
            inactived_at=None,
            is_verified=False,
            verified_at=None,
            created_at=now,
            updated_at=now,
            deleted=False, role=UserRole.USER.value,
            deleted_at=None
        )

        async with self._uow:
            # Save user
            await self._user_repository.save(new_user)

            # Determine OTP delivery method
            provider_type = "email" if request.email else "phone"
            provider_value = request.email if request.email else request.phone
            
            if not provider_value:
                raise ValueError("Either email or phone must be provided for OTP verification")

            # 1. Create Session first (Requirement: Session before OTP)
            session_id = self._uuid_generator.generate()
            session_expires_at = self._datetime_utils.add_timedelta(now, timedelta(minutes=10))

            session_domain = SessionDomain(
                id=session_id,
                created_at=now,
                expired_at=session_expires_at,
                session_type=SessionType.REQUEST,
                status=SessionStatus.ACTIVE,
                identifier=request.device_fingerprint or "unknown",
                ip_address=request.ip_address,
                user_id=new_user_id,
                payload={
                    "provider_type": provider_type,
                    "provider_value": provider_value,
                    "purpose": OtpPurpose.REGISTRATION.value
                }
            )

            # Save Session to Redis & DB (via SessionLookupService which implements ISessionRepository)
            await self._session_repository.save(session_domain)

            # 2. Prepare OTP Request (linked to Session)
            otp_request = SendOtpRequestDTO(
                provider_type=provider_type,
                provider_value=provider_value,
                purpose=OtpPurpose.REGISTRATION.value,
                device_fingerprint=request.device_fingerprint,
                ip_address=request.ip_address,
                user_agent=None,
                user_id=new_user_id,
                session_id=session_id # Pass the existing session_id
            )

            await self._uow.commit()

        # 3. Send OTP (Outside transaction via Background Tasks)
        # We pass 'deps' so the background task can create its own DB session
        background_tasks.add_task(send_otp_background_task, deps, otp_request)
            
        return new_user_id, session_id

    async def verify_registration(
        self,
        user_id: UUID,
        session_id: UUID,
        otp_code: str,
        device_fingerprint: str | None = None
    ) -> None:
        # Validate OTP
        otp_request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code=otp_code,
            device_fingerprint=device_fingerprint
        )

        validation_result = await self._otp_service.validate_otp(otp_request)

        if not validation_result.is_valid:
            raise ValueError(validation_result.error_message or "Invalid OTP")

        async with self._uow:
            # Get user
            user = await self._user_repository.find_by_id(user_id)
            if not user:
                raise ValueError("User not found")

            # Mark user as verified and active
            now = self._datetime_utils.now_utc()
            user.mark_verified(now)
            user.mark_active(now)

            # Update user
            if hasattr(self._user_repository, 'update'):
                await self._user_repository.update(user)
            else:
                await self._user_repository.save(user)

            # Optionally update session status?
            # session = await self._session_repository.get_by_id(session_id)
            # if session:
            #    session.status = SessionStatus.REVOKED # or EXPIRED?
            #    await self._session_repository.save(session)

            await self._uow.commit()

    async def resend_verification_otp(
        self,
        user_id: UUID,
        via: str,
        device_fingerprint: str | None = None,
        ip_address: str | None = None
    ) -> OtpResponseDTO:
        async with self._uow:
            # Get user
            user = await self._user_repository.find_by_id(user_id)
            if not user:
                raise ValueError("User not found")

            # Determine provider
            provider_value = None
            provider_type = via.lower()

            if provider_type == "email":
                provider_value = user.email
            elif provider_type in ["phone", "whatsapp", "sms"]:
                provider_value = user.phone

            if not provider_value:
                raise ValueError(f"User does not have {provider_type} registered")

            # For resend, we need to know the session_id?
            # The interface only takes user_id.
            # We should probably look up active session for this user?
            # But here we generate a NEW session or reuse?
            # "For resend, it will can be called on http or just on function classes."
            # Usually resend needs session_id.
            # If function signature doesn't provide session_id, we might need to find it.
            # But the current signature is:
            # resend_verification_otp(self, user_id, via, ...)

            # Since I updated ISessionRepository, I could use `find_active_by_user` IF I hadn't removed it.
            # I removed it because DatabaseSessionRepository didn't implement it.

            # So I will generate a NEW session and OTP.

            session_id = self._uuid_generator.generate()
            now = self._datetime_utils.now_utc()
            session_expires_at = self._datetime_utils.add_timedelta(now, timedelta(minutes=10))

            session_domain = SessionDomain(
                id=session_id,
                created_at=now,
                expired_at=session_expires_at,
                session_type=SessionType.REQUEST,
                status=SessionStatus.ACTIVE,
                identifier=device_fingerprint or "unknown",
                ip_address=ip_address,
                user_id=user_id,
                payload={
                    "provider_type": provider_type,
                    "provider_value": provider_value,
                    "purpose": OtpPurpose.REGISTRATION.value,
                    "is_resend": True
                }
            )
            await self._session_repository.save(session_domain)

            # Resend OTP (Use SendOtp logic because we have new session)
            otp_request = SendOtpRequestDTO(
                provider_type=provider_type,
                provider_value=provider_value,
                purpose=OtpPurpose.REGISTRATION.value,
                device_fingerprint=device_fingerprint or "resend_action",
                ip_address=ip_address or "0.0.0.0",
                user_agent=None,
                user_id=user_id,
                session_id=session_id
            )

            return await self._otp_service.send_otp(otp_request)
