from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from uuid import UUID
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.login.LoginDTO import LoginRequestDTO, ValidateLoginOtpDTO
from app.infrastructure.dependencies import Dependencies, get_global_deps

router = APIRouter(prefix="/auth", tags=["authentication"])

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
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Register new user and send OTP verification
    """
    try:
        registration_service = await deps.get_user_registration_service()

        # Execute registration
        user_id, session_id = await registration_service.execute(request)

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
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Log error here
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
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/resend-verification")
async def resend_verification(
    user_id: UUID,
    via: str,  # "email" or "phone"
    device_fingerprint: str | None = None,
    ip_address: str | None = None,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Resend verification OTP
    """
    try:
        registration_service = await deps.get_user_registration_service()

        otp_response = await registration_service.resend_verification_otp(
            user_id=user_id,
            via=via,
            device_fingerprint=device_fingerprint,
            ip_address=ip_address
        )

        return {
            "session_id": str(otp_response.session_id),
            "expires_at": otp_response.expires_at.isoformat(),
            "message": f"Verification OTP sent via {via}"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/login")
async def login(
    request: LoginRequestDTO,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Initiate login: check credentials and send OTP
    """
    try:
        login_service = await deps.get_user_login_service()
        response = await login_service.initiate_login(request)

        return {
            "session_id": str(response.session_id),
            "message": response.message,
            "next_step": response.next_step,
            "expires_at": response.expires_at.isoformat() if response.expires_at else None
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/login/verify")
async def verify_login(
    request: ValidateLoginOtpDTO,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Verify login OTP and issue tokens
    """
    try:
        login_service = await deps.get_user_login_service()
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
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")
