from abc import ABC, abstractmethod
from uuid import UUID
from fastapi import BackgroundTasks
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
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies


class IUserProfileService(ABC):
    @abstractmethod
    async def get_profile(self, user_id: UUID) -> UserProfileResponseDTO:
        pass

    @abstractmethod
    async def update_profile_info(
        self, user_id: UUID, request: UpdateProfileInfoRequestDTO
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def initiate_email_update(
        self,
        user_id: UUID,
        request: UpdateEmailRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies"
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def verify_email_update(
        self, user_id: UUID, request: VerifyEmailUpdateRequestDTO
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def initiate_phone_update(
        self,
        user_id: UUID,
        request: UpdatePhoneRequestDTO,
        background_tasks: BackgroundTasks,
        deps: "Dependencies"
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def verify_phone_update(
        self, user_id: UUID, request: VerifyPhoneUpdateRequestDTO
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def change_password(
        self, user_id: UUID, request: ChangePasswordRequestDTO
    ) -> ProfileOperationResponseDTO:
        pass

    @abstractmethod
    async def delete_account(
        self, user_id: UUID, request: DeleteAccountRequestDTO
    ) -> ProfileOperationResponseDTO:
        pass
