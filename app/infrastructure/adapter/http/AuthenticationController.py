import structlog
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request, status
from uuid import UUID
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.login.LoginDTO import LoginRequestDTO, ValidateLoginOtpDTO
from app.application.user.forget_password.ForgetPasswordDTO import (
    ForgetPasswordRequestDTO,
    VerifyForgetPasswordOtpDTO,
    ResetPasswordRequestDTO
)
from app.infrastructure.dependencies import Dependencies, get_global_deps
from app.application.utils.NetworkUtils import NetworkUtils
from app.infrastructure.adapter.http.dependencies.AuthDependency import get_current_user_token_payload

router = APIRouter(prefix="/auth", tags=["authentication"])
logger = structlog.get_logger()

async def send_welcome_notification(user_id: UUID, email: str | None = None, phone: str | None = None) -> None:
    """
    Background task untuk send welcome notification
    """
    # Implementasi send email/SMS welcome
    pass

@router.post("/register")
async def register_user(
    request: RegisterUserRequestDTO,
    background_tasks: BackgroundTasks,
    http_request: Request,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Register new user and send OTP verification
    """
    try:
        registration_service = await deps.get_user_registration_service()

        # Override IP from Request
        client_ip = NetworkUtils.get_client_ip(http_request)
        if hasattr(request, 'ip_address'):
             # We create a new DTO or modify the existing one if it's mutable/we treat it as such for the service layer
             # Since Pydantic models are frozen by default if configured so, we might need `model_copy`
             request = request.model_copy(update={"ip_address": client_ip})

        # Execute registration (OTP sending is now delegated to background_tasks passed to execute)
        # We pass 'deps' so the service can pass it to the background task
        user_id, session_id = await registration_service.execute(request, background_tasks, deps)

        # Background task untuk send welcome email, dll
        background_tasks.add_task(
            send_welcome_notification,
            user_id=user_id,
            email=request.email,
            phone=request.phone
        )

        return {
            "user_id": str(user_id),
            "session_id": str(session_id),
            "message": "Registration successful. Please verify your email/phone with OTP.",
            "next_step": "verify_otp"
        }

    except ValueError as e:
        logger.warning("Registration validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Registration failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/verify-registration")
async def verify_registration(
    user_id: UUID,
    session_id: UUID,
    otp_code: str,
    device_fingerprint: str | None = None,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Verify registration with OTP
    """
    try:
        registration_service = await deps.get_user_registration_service()

        await registration_service.verify_registration(
            user_id=user_id,
            session_id=session_id,
            otp_code=otp_code,
            device_fingerprint=device_fingerprint
        )

        return {
            "success": True,
            "message": "Account verified successfully. You can now login.",
            "user_id": str(user_id)
        }

    except ValueError as e:
        logger.warning("Verification validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Verification failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/resend-verification")
async def resend_verification(
    user_id: UUID,
    via: str,  # "email" or "phone"
    http_request: Request,
    device_fingerprint: str | None = None,
    # ip_address: str | None = None, # Remove direct dependency, use request
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Resend verification OTP
    """
    try:
        registration_service = await deps.get_user_registration_service()
        client_ip = NetworkUtils.get_client_ip(http_request)

        otp_response = await registration_service.resend_verification_otp(
            user_id=user_id,
            via=via,
            device_fingerprint=device_fingerprint,
            ip_address=client_ip
        )

        return {
            "session_id": str(otp_response.session_id),
            "expires_at": otp_response.expires_at.isoformat(),
            "message": f"Verification OTP sent via {via}"
        }

    except ValueError as e:
        logger.warning("Resend validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Resend failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/login")
async def login(
    request: LoginRequestDTO,
    background_tasks: BackgroundTasks,
    http_request: Request,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Initiate login: check credentials and send OTP
    """
    try:
        login_service = await deps.get_user_login_service()

        client_ip = NetworkUtils.get_client_ip(http_request)
        request = request.model_copy(update={"ip_address": client_ip})

        response = await login_service.initiate_login(request, background_tasks, deps)

        return {
            "session_id": str(response.session_id),
            "message": response.message,
            "next_step": response.next_step,
            "expires_at": response.expires_at.isoformat() if response.expires_at else None
        }
    except ValueError as e:
        logger.warning("Login validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Login failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/login/verify")
async def verify_login(
    request: ValidateLoginOtpDTO,
    http_request: Request,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Verify login OTP and issue tokens
    """
    try:
        login_service = await deps.get_user_login_service()

        client_ip = NetworkUtils.get_client_ip(http_request)
        request = request.model_copy(update={"ip_address": client_ip})

        response = await login_service.verify_login(request)

        return {
            "session_id": str(response.session_id),
            "message": response.message,
            "next_step": response.next_step,
            "access_token": response.access_token,
            "refresh_token": response.refresh_token,
            "expires_at": response.expires_at.isoformat() if response.expires_at else None
        }
    except ValueError as e:
        logger.warning("Login verify validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Login verify failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/logout")
async def logout(
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        session_id = UUID(current_user_payload.get("sid"))
        user_id = UUID(current_user_payload.get("sub"))

        session_service = await deps.get_user_session_management_service()
        await session_service.revoke_session(session_id, user_id)

        return {"message": "Logged out successfully"}

    except ValueError as e:
        logger.warning("Logout validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Logout failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions")
async def list_user_sessions(
    active_only: bool = True,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        current_session_id = UUID(current_user_payload.get("sid"))

        session_service = await deps.get_user_session_management_service()
        sessions = await session_service.get_user_sessions(user_id, active_only)

        for session in sessions:
            if session.session_id == current_session_id:
                session = session.model_copy(update={"is_current": True})

        return {
            "sessions": [s.model_dump(mode="json") for s in sessions],
            "count": len(sessions)
        }

    except ValueError as e:
        logger.warning("List sessions validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("List sessions failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/{session_id}")
async def get_session_detail(
    session_id: UUID,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))

        session_service = await deps.get_user_session_management_service()
        session_detail = await session_service.get_session_detail(session_id, user_id)

        return session_detail.model_dump(mode="json")

    except ValueError as e:
        logger.warning("Get session detail validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Get session detail failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/sessions/{session_id}")
async def revoke_specific_session(
    session_id: UUID,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))

        session_service = await deps.get_user_session_management_service()
        await session_service.revoke_session(session_id, user_id)

        return {"message": "Session revoked successfully"}

    except ValueError as e:
        logger.warning("Revoke session validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Revoke session failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/sessions/revoke-all-others")
async def revoke_all_other_sessions(
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))
        current_session_id = UUID(current_user_payload.get("sid"))

        session_service = await deps.get_user_session_management_service()
        count = await session_service.revoke_all_except_current(user_id, current_session_id)

        return {
            "revoked_count": count,
            "message": f"Successfully revoked {count} session(s)"
        }

    except ValueError as e:
        logger.warning("Revoke all sessions validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Revoke all sessions failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/history")
async def get_session_history(
    limit: int = 50,
    offset: int = 0,
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))

        session_service = await deps.get_user_session_management_service()
        history = await session_service.get_session_history(user_id, limit, offset)

        return {
            "sessions": [s.model_dump(mode="json") for s in history],
            "limit": limit,
            "offset": offset
        }

    except ValueError as e:
        logger.warning("Get session history validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Get session history failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/analytics")
async def get_session_analytics(
    current_user_payload: dict = Depends(get_current_user_token_payload),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    try:
        user_id = UUID(current_user_payload.get("sub"))

        session_service = await deps.get_user_session_management_service()
        analytics = await session_service.get_session_analytics(user_id)

        return analytics.model_dump(mode="json")

    except ValueError as e:
        logger.warning("Get session analytics validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Get session analytics failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/forget-password")
async def forget_password(
    request: ForgetPasswordRequestDTO,
    background_tasks: BackgroundTasks,
    http_request: Request,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Initiate forget password flow.
    """
    try:
        service = await deps.get_user_forget_password_service()

        client_ip = NetworkUtils.get_client_ip(http_request)
        request = request.model_copy(update={"ip_address": client_ip})

        user_id, session_id = await service.initiate_forget_password(request, background_tasks, deps)

        return {
            "message": "Password reset OTP sent.",
            "session_id": str(session_id),
            "user_id": str(user_id), # Optional: usually mostly for debugging or if FE needs it
            "next_step": "verify_otp"
        }
    except ValueError as e:
        logger.warning("Forget password validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Forget password failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/forget-password/verify")
async def verify_forget_password_otp(
    request: VerifyForgetPasswordOtpDTO,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Verify OTP for forget password.
    """
    try:
        service = await deps.get_user_forget_password_service()
        await service.verify_otp(request)

        return {
            "message": "OTP verified successfully.",
            "next_step": "reset_password"
        }
    except ValueError as e:
        logger.warning("Forget password verify validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Forget password verify failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequestDTO,
    http_request: Request,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Reset password after verification.
    """
    try:
        service = await deps.get_user_forget_password_service()

        client_ip = NetworkUtils.get_client_ip(http_request)
        request = request.model_copy(update={"ip_address": client_ip})

        await service.reset_password(request)

        return {
            "message": "Password reset successfully. Please login with your new password.",
            "next_step": "login"
        }
    except ValueError as e:
        logger.warning("Reset password validation error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Reset password failed", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
