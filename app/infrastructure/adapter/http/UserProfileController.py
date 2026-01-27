import structlog
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from uuid import UUID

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
from app.infrastructure.dependencies import Dependencies, get_global_deps
from app.infrastructure.adapter.http.dependencies.AuthDependency import get_current_user_token_payload

router = APIRouter(prefix="/profile", tags=["user-profile"])
logger = structlog.get_logger()


@router.get("/me", response_model=UserProfileResponseDTO)
async def get_my_profile(
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> UserProfileResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.get_profile(user_id)

    except ValueError as e:
        logger.warning("Get profile validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Get profile failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/info", response_model=ProfileOperationResponseDTO)
async def update_profile_info(
    request: UpdateProfileInfoRequestDTO,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.update_profile_info(user_id, request)

    except ValueError as e:
        logger.warning("Update profile info validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Update profile info failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/email/update", response_model=ProfileOperationResponseDTO)
async def initiate_email_update(
    request: UpdateEmailRequestDTO,
    background_tasks: BackgroundTasks,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.initiate_email_update(user_id, request, background_tasks, deps)

    except ValueError as e:
        logger.warning("Initiate email update validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Initiate email update failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/email/verify", response_model=ProfileOperationResponseDTO)
async def verify_email_update(
    request: VerifyEmailUpdateRequestDTO,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.verify_email_update(user_id, request)

    except ValueError as e:
        logger.warning("Verify email update validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Verify email update failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/phone/update", response_model=ProfileOperationResponseDTO)
async def initiate_phone_update(
    request: UpdatePhoneRequestDTO,
    background_tasks: BackgroundTasks,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.initiate_phone_update(user_id, request, background_tasks, deps)

    except ValueError as e:
        logger.warning("Initiate phone update validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Initiate phone update failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/phone/verify", response_model=ProfileOperationResponseDTO)
async def verify_phone_update(
    request: VerifyPhoneUpdateRequestDTO,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.verify_phone_update(user_id, request)

    except ValueError as e:
        logger.warning("Verify phone update validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Verify phone update failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/password", response_model=ProfileOperationResponseDTO)
async def change_password(
    request: ChangePasswordRequestDTO,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        return await profile_service.change_password(user_id, request)

    except ValueError as e:
        logger.warning("Change password validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Change password failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/account", response_model=ProfileOperationResponseDTO)
async def delete_account(
    request: DeleteAccountRequestDTO,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> ProfileOperationResponseDTO:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        profile_service = await deps.get_user_profile_service()
        result = await profile_service.delete_account(user_id, request)

        return result

    except ValueError as e:
        logger.warning("Delete account validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Delete account failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
