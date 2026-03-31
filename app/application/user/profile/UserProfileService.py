import asyncio
from uuid import UUID
from datetime import datetime
from fastapi import BackgroundTasks
import structlog

from app.application.user.profile.IUserProfileService import IUserProfileService
from app.application.user.profile.ProfileDTO import (
    UserProfileResponseDTO,
    UpdateProfileInfoRequestDTO,
    UpdateEmailRequestDTO,
    VerifyEmailUpdateRequestDTO,
    UpdatePhoneRequestDTO,
    VerifyPhoneUpdateRequestDTO,
    ChangePasswordRequestDTO,
    DeleteAccountRequestDTO,
    ProfileOperationResponseDTO
)
from app.application.user.repository.IUserRepository import IUserRepository
from app.application.user.otp.IOtpManagement import IOtpManagement
from app.application.user.otp.OtpDTO import SendOtpRequestDTO, ValidateOtpRequestDTO
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.session.SessionDTO import CreateOtpSessionRequestDTO
from app.application.user.session_management.IUserSessionManagement import IUserSessionManagement
from app.application.utils.Cryptography import ISalter
from app.application.utils.DateTime import DateTimeProtocol
from app.application.utils.UuidGenerator import UuidGeneratorProtocol
from app.config.database.UnitOfWork import IUnitOfWork
from app.domain.factory.object.ValueObject import OtpPurpose, SessionType, OtpDeliveryMethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies

logger = structlog.get_logger()


class UserProfileService(IUserProfileService):
    def __init__(
        self,
        user_repository: IUserRepository,
        otp_service: IOtpManagement,
        session_repository: ISessionRepository,
        session_management_service: IUserSessionManagement,
        password_hasher: ISalter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_utils: DateTimeProtocol,
        uow: IUnitOfWork
    ):
        self._user_repo = user_repository
        self._otp_service = otp_service
        self._session_repo = session_repository
        self._session_management = session_management_service
        self._hasher = password_hasher
        self._uuid_gen = uuid_generator
        self._datetime = datetime_utils
        self._uow = uow

    async def get_profile(self, user_id: UUID) -> UserProfileResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        return UserProfileResponseDTO(
            user_id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            company=user.company,
            region=user.region,
            role=user.role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            created_at=user.created_at,
            updated_at=user.updated_at
        )

    async def update_profile_info(
        self, user_id: UUID, request: UpdateProfileInfoRequestDTO
    ) -> ProfileOperationResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        if not user.is_active:
            raise ValueError("User account is not active")

        now = self._datetime.now_utc()
        user.update_profile_info(
            username=request.username,
            company=request.company,
            region=request.region,
            updated_time=now
        )

        await self._user_repo.update(user)
        await self._uow.commit()

        return ProfileOperationResponseDTO(
            success=True,
            message="Profile updated successfully"
        )

    async def initiate_email_update(
        self,
        user_id: UUID,
        request: UpdateEmailRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies"
    ) -> ProfileOperationResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        if not user.is_active:
            raise ValueError("User account is not active")

        existing_user = await self._user_repo.find_by_email(request.new_email)
        if existing_user and existing_user.id != user_id:
            raise ValueError("Email already in use by another account")

        session_request = CreateOtpSessionRequestDTO(
            user_id=user_id,
            session_type=SessionType.REQUEST,
            ip_address=request.ip_address or "unknown",
            device_fingerprint=request.device_fingerprint,
            payload={"pending_email": request.new_email, "purpose": "email_update"}
        )
        session = await self._session_repo.create_otp_session(session_request)

        otp_request = SendOtpRequestDTO(
            user_id=user_id,
            session_id=session.id,
            purpose=OtpPurpose.EMAIL_UPDATE,
            delivery_method=OtpDeliveryMethod.EMAIL,
            contact=request.new_email,
            device_fingerprint=request.device_fingerprint,
            ip_address=request.ip_address or "unknown"
        )

        otp_response = await self._otp_service.send_otp(otp_request, background_tasks, deps)

        return ProfileOperationResponseDTO(
            success=True,
            message="Verification code sent to new email address",
            session_id=session.id,
            expires_at=otp_response.expires_at
        )

    async def verify_email_update(
        self, user_id: UUID, request: VerifyEmailUpdateRequestDTO
    ) -> ProfileOperationResponseDTO:
        session = await self._session_repo.get_by_id(request.session_id)
        if not session:
            raise ValueError("Invalid session")

        if session.user_id != user_id:
            raise ValueError("Session does not belong to user")

        pending_email = session.payload.get("pending_email") if session.payload else None
        if not pending_email:
            raise ValueError("No pending email update found")

        validate_request = ValidateOtpRequestDTO(
            user_id=user_id,
            session_id=request.session_id,
            otp_code=request.otp_code,
            purpose=OtpPurpose.EMAIL_UPDATE
        )

        validation_result = await self._otp_service.validate_otp(validate_request)
        if not validation_result.is_valid:
            raise ValueError(validation_result.error_message or "Invalid verification code")

        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        now = self._datetime.now_utc()
        user.confirm_email_update(pending_email, now)

        await self._user_repo.update(user)
        await self._uow.commit()

        return ProfileOperationResponseDTO(
            success=True,
            message="Email updated successfully"
        )

    async def initiate_phone_update(
        self,
        user_id: UUID,
        request: UpdatePhoneRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies"
    ) -> ProfileOperationResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        if not user.is_active:
            raise ValueError("User account is not active")

        existing_user = await self._user_repo.find_by_phone(request.new_phone)
        if existing_user and existing_user.id != user_id:
            raise ValueError("Phone number already in use by another account")

        session_request = CreateOtpSessionRequestDTO(
            user_id=user_id,
            session_type=SessionType.REQUEST,
            ip_address=request.ip_address or "unknown",
            device_fingerprint=request.device_fingerprint,
            payload={"pending_phone": request.new_phone, "purpose": "phone_update"}
        )
        session = await self._session_repo.create_otp_session(session_request)

        otp_request = SendOtpRequestDTO(
            user_id=user_id,
            session_id=session.id,
            purpose=OtpPurpose.PHONE_UPDATE,
            delivery_method=OtpDeliveryMethod.WHATSAPP,
            contact=request.new_phone,
            device_fingerprint=request.device_fingerprint,
            ip_address=request.ip_address or "unknown"
        )

        otp_response = await self._otp_service.send_otp(otp_request, background_tasks, deps)

        return ProfileOperationResponseDTO(
            success=True,
            message="Verification code sent to new phone number",
            session_id=session.id,
            expires_at=otp_response.expires_at
        )

    async def verify_phone_update(
        self, user_id: UUID, request: VerifyPhoneUpdateRequestDTO
    ) -> ProfileOperationResponseDTO:
        session = await self._session_repo.get_by_id(request.session_id)
        if not session:
            raise ValueError("Invalid session")

        if session.user_id != user_id:
            raise ValueError("Session does not belong to user")

        pending_phone = session.payload.get("pending_phone") if session.payload else None
        if not pending_phone:
            raise ValueError("No pending phone update found")

        validate_request = ValidateOtpRequestDTO(
            user_id=user_id,
            session_id=request.session_id,
            otp_code=request.otp_code,
            purpose=OtpPurpose.PHONE_UPDATE
        )

        validation_result = await self._otp_service.validate_otp(validate_request)
        if not validation_result.is_valid:
            raise ValueError(validation_result.error_message or "Invalid verification code")

        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        now = self._datetime.now_utc()
        user.confirm_phone_update(pending_phone, now)

        await self._user_repo.update(user)
        await self._uow.commit()

        return ProfileOperationResponseDTO(
            success=True,
            message="Phone number updated successfully"
        )

    async def change_password(
        self, user_id: UUID, request: ChangePasswordRequestDTO
    ) -> ProfileOperationResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        if not user.is_active:
            raise ValueError("User account is not active")

        def _verify():
            res = self._hasher.verify_password(request.old_password.get_secret_value(), user.password)
            if asyncio.iscoroutine(res):
                loop = asyncio.new_event_loop()
                return loop.run_until_complete(res)
            return res

        is_valid = await asyncio.to_thread(_verify)

        if not is_valid:
            raise ValueError("Current password is incorrect")

        def _hash():
            res = self._hasher.hash_password(request.new_password.get_secret_value())
            if asyncio.iscoroutine(res):
                loop = asyncio.new_event_loop()
                return loop.run_until_complete(res)
            return res

        new_hashed_password = await asyncio.to_thread(_hash)

        now = self._datetime.now_utc()
        user.change_password(new_hashed_password, now)

        await self._user_repo.update(user)
        await self._uow.commit()

        logger.info("Password changed", user_id=str(user_id))

        return ProfileOperationResponseDTO(
            success=True,
            message="Password changed successfully"
        )

    async def delete_account(
        self, user_id: UUID, request: DeleteAccountRequestDTO
    ) -> ProfileOperationResponseDTO:
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        def _verify_delete():
            res = self._hasher.verify_password(request.confirm_password.get_secret_value(), user.password)
            if asyncio.iscoroutine(res):
                loop = asyncio.new_event_loop()
                return loop.run_until_complete(res)
            return res

        is_valid = await asyncio.to_thread(_verify_delete)

        if not is_valid:
            raise ValueError("Password is incorrect")

        now = self._datetime.now_utc()
        user.prepare_for_soft_delete(now)

        await self._user_repo.update(user)
        await self._uow.commit()

        logger.info("Account deleted", user_id=str(user_id), reason=request.reason)

        return ProfileOperationResponseDTO(
            success=True,
            message="Account deleted successfully"
        )
