from uuid import UUID
from datetime import datetime

from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeProtocol
from app.application.utils.UuidGenerator import UuidGeneratorProtocol

from app.application.user.register.IRegisterUser import IRegisterUser
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.repository.IUserRepository import IUserRepository

from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO, OtpResponseDTO
from app.application.user.session.SessionDTO import CreateOtpSessionRequestDTO

from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import OtpPurpose, SessionType, AuthProviderType
from app.config.database.UnitOfWork import IUnitOfWork

class UserRegistrationService(IRegisterUser):
    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,  # NEW: untuk menyimpan session
        otp_service: IOtpManagement,
        password_hasher: ISalter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_utils: DateTimeProtocol,
        uow: IUnitOfWork,
    ):
        self._user_repository = user_repository
        self._session_repository = session_repository  # NEW
        self._otp_service = otp_service
        self._password_hasher = password_hasher
        self._uuid_generator = uuid_generator
        self._datetime_utils = datetime_utils
        self._uow = uow

    async def execute(
        self,
        request: RegisterUserRequestDTO,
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
        hashed_password = self._password_hasher.hash_password(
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
            deleted=False,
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

            # Send OTP for verification
            otp_request = SendOtpRequestDTO(
                provider_type=provider_type,
                provider_value=provider_value,
                purpose=OtpPurpose.REGISTRATION.value,  # Perhatikan: .value untuk enum
                device_fingerprint=request.device_fingerprint,
                ip_address=request.ip_address,
                user_agent=None,  # Bisa ditambahkan dari request jika ada
                user_id=new_user_id  # NEW: Link OTP ke user
            )

            otp_response = await self._otp_service.send_otp(otp_request)
            
            await self._uow.commit()
            
            return new_user_id, otp_response.session_id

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

            # Resend OTP
            otp_request = SendOtpRequestDTO(
                provider_type=provider_type,
                provider_value=provider_value,
                purpose=OtpPurpose.REGISTRATION.value,
                device_fingerprint=device_fingerprint or "resend_action",
                ip_address=ip_address or "0.0.0.0",
                user_agent=None,
                user_id=user_id
            )

            return await self._otp_service.send_otp(otp_request)