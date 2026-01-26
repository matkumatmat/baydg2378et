import asyncio
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import BackgroundTasks

from app.application.user.login.ILoginUser import ILoginUser
from app.application.user.login.LoginDTO import LoginRequestDTO, LoginResponseDTO, ValidateLoginOtpDTO
from app.application.user.repository.IUserRepository import IUserRepository
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.otp.OtpBackgroundService import send_otp_background_task
from app.application.authentication.token.ITokenService import ITokenService
from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeProtocol
from typing import TYPE_CHECKING
from app.application.utils.UuidGenerator import UuidGeneratorProtocol
from app.config.database.UnitOfWork import IUnitOfWork

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies

from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import SessionType, SessionStatus, OtpPurpose
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO

class UserLoginService(ILoginUser):
    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,
        otp_service: IOtpManagement,
        token_service: ITokenService,
        password_hasher: ISalter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_utils: DateTimeProtocol,
        uow: IUnitOfWork
    ):
        self._user_repo = user_repository
        self._session_repo = session_repository
        self._otp_service = otp_service
        self._token_service = token_service
        self._hasher = password_hasher
        self._uuid_gen = uuid_generator
        self._datetime = datetime_utils
        self._uow = uow

    async def initiate_login(self, request: LoginRequestDTO, background_tasks: BackgroundTasks, deps: "Dependencies") -> LoginResponseDTO:
        # 1. Identify User
        user = None
        if request.email:
            user = await self._user_repo.find_by_email(request.email)
        elif request.phone:
            user = await self._user_repo.find_by_phone(request.phone)

        if not user:
            # Prevent enumeration: pretend to send OTP or return generic error?
            # For now, simplistic approach
            raise ValueError("Invalid credentials")

        # 2. Validate Password (if provided)
        # Requirement: "send credential + otp created on redis"
        # If password is provided, we check it.
        if request.password:
            is_valid = await asyncio.to_thread(
                self._hasher.verify_password,
                request.password,
                user.password
            )
            if not is_valid:
                raise ValueError("Invalid credentials")

        # 3. Create Session (Purpose: LOGIN)
        session_id = self._uuid_gen.generate()
        now = self._datetime.now_utc()
        # Session valid for 10 mins for OTP verification
        expired_at = self._datetime.add_timedelta(now, timedelta(minutes=10))

        provider_type = "email" if request.email else "phone"
        provider_value = request.email if request.email else request.phone

        session = SessionDomain(
            id=session_id,
            created_at=now,
            expired_at=expired_at,
            session_type=SessionType.REQUEST,
            status=SessionStatus.ACTIVE,
            identifier=request.device_fingerprint or "unknown",
            ip_address=request.ip_address,
            user_id=user.id,
            payload={
                "purpose": OtpPurpose.LOGIN.value,
                "provider_type": provider_type,
                "provider_value": provider_value
            }
        )

        await self._session_repo.save(session)

        # 4. Send OTP
        otp_request = SendOtpRequestDTO(
            provider_type=provider_type,
            provider_value=provider_value,
            purpose=OtpPurpose.LOGIN.value,
            device_fingerprint=request.device_fingerprint,
            ip_address=request.ip_address,
            user_agent=None,
            user_id=user.id,
            session_id=session_id
        )

        # otp_response = await self._otp_service.send_otp(otp_request)
        # Use background task for sending OTP to avoid blocking response
        background_tasks.add_task(send_otp_background_task, deps, otp_request)

        # Calculate expiration manually since we don't wait for response
        # Default OTP policy is usually 5 minutes or configured in factory
        # We can approximate or fetch policy. For now, we use the session expiration or a standard 5m.
        # But `otp_response.expires_at` was convenient.
        # Let's assume standard policy of 5 minutes for OTP from now.
        otp_expires_at = self._datetime.add_timedelta(self._datetime.now_utc(), timedelta(minutes=5))

        return LoginResponseDTO(
            session_id=session_id,
            message=f"OTP sent to {provider_value}",
            next_step="verify_otp",
            expires_at=otp_expires_at
        )

    async def verify_login(self, request: ValidateLoginOtpDTO) -> LoginResponseDTO:
        # 1. Validate OTP
        validation_result = await self._otp_service.validate_otp(
            ValidateOtpRequestDTO(
                session_id=request.session_id,
                otp_code=request.otp_code,
                device_fingerprint=request.device_fingerprint
            )
        )

        if not validation_result.is_valid:
            raise ValueError(validation_result.error_message or "Invalid OTP")

        # 2. Retrieve Session to get User ID
        session = await self._session_repo.get_by_id(request.session_id)
        if not session:
            raise ValueError("Session not found")

        user_id = session.user_id

        # 3. Generate Tokens
        access_token = self._token_service.generate_access_token(user_id, session.id)
        refresh_token = self._token_service.generate_refresh_token(user_id, session.id)

        # 4. Update Session to Authenticated
        # Ideally we create a NEW session for the authenticated state or upgrade existing one.
        # Let's upgrade existing one for simplicity, or create new if we want clean slate.
        # "validate credential with their temporary session... before stored on client sides"

        session.status = SessionStatus.ACTIVE
        session.session_type = SessionType.AUTHENTICATED
        # Extend expiration for the actual login session duration
        session.expired_at = self._datetime.add_timedelta(self._datetime.now_utc(), timedelta(days=7))

        await self._session_repo.save(session)

        return LoginResponseDTO(
            session_id=session.id,
            message="Login successful",
            next_step="authenticated",
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=session.expired_at
        )
