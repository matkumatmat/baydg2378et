
from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeConverter
from app.application.utils.UuidGenerator import UuidGenerator

from app.application.user.register.IRegisterUser import IRegisterUser
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.repository.IUserRepository import IUserRepository

from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import OtpResponseDTO, SendOtpRequestDTO, ValidateOtpRequestDTO

from app.config.database.UnitOfWork import IUnitOfWork
from app.domain.authentication.User import User
from app.domain.factory.object.ValueObject import OtpPurpose
from uuid import UUID

class UserRegistrationService(IRegisterUser):
    def __init__(
        self,
        user_repository: IUserRepository,
        otp_service: IOtpManagement,
        password_hasher: ISalter,
        uow: IUnitOfWork,
    ):
        self._user_repository = user_repository
        self._otp_service = otp_service
        self._password_hasher = password_hasher
        self._uow = uow

    async def execute(
        self,
        request: RegisterUserRequestDTO,
        correlation_id: UUID | None = None
        ) -> UUID:
        if request.email:
            existing_email = await self._user_repository.find_by_email(request.email)
            if existing_email:
                raise ValueError("Email already registered")

        if request.phone:
            existing_phone = await self._user_repository.find_by_phone(request.phone)
            if existing_phone:
                raise ValueError("Phone already registered")

        hashed_password = self._password_hasher.hash_password(request.password.get_secret_value())

        now = DateTimeConverter.now_utc()
        new_user_id = UuidGenerator().generate()

        new_user = User(
            id=new_user_id,
            username=request.username,
            email=request.email,
            phone=request.phone,
            region=request.region,
            company=request.company,
            password=hashed_password,
            is_active=False,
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
            await self._user_repository.save(new_user)

            provider_type = "email" if request.email else "phone"
            provider_value = request.email if request.email else request.phone
            if provider_value:
                otp_request = SendOtpRequestDTO(
                    provider_type=provider_type,
                    provider_value=provider_value,
                    purpose=OtpPurpose.REGISTRATION,
                    device_fingerprint=request.device_fingerprint,
                    ip_address=request.ip_address
                    )

                await self._otp_service.send_otp(otp_request)

            await self._uow.commit()

        return new_user_id

    async def verify_registration(
        self,
        user_id: UUID,
        session_id: UUID,
        otp_code: str
    ) -> None:
        otp_request = ValidateOtpRequestDTO(
            session_id=session_id,
            otp_code=otp_code
        )

        validation_result = await self._otp_service.validate_otp(otp_request)

        if not validation_result.is_valid:
            raise ValueError(validation_result.error_message or "Invalid OTP")

        async with self._uow:
            user = await self._user_repository.find_by_id(user_id)
            if not user:
                raise ValueError("User not found")

            now = DateTimeConverter.now_utc()
            user.mark_verified(now)
            user.mark_active(now)

            if hasattr(self._user_repository, 'update'):
                await self._user_repository.update(user)
            else:
                await self._user_repository.save(user)

            await self._uow.commit()
    
    async def resend_verification_otp(
        self,
        user_id: UUID,
        via: str
    ) -> OtpResponseDTO:
        user = await self._user_repository.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        provider_value = None
        provider_type = via.lower()

        if provider_type == "email":
            provider_value = user.email
        elif provider_type in ["phone", "whatsapp"]:
            provider_value = user.phone

        if not provider_value:
            raise ValueError(f"User does not have {provider_type} registered")

        otp_request = SendOtpRequestDTO(
            provider_type=provider_type,
            provider_value=provider_value,
            purpose=OtpPurpose.REGISTRATION,
            device_fingerprint="resend_action",
            ip_address="0.0.0.0"
        )

        return await self._otp_service.send_otp(otp_request)
