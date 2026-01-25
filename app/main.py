from fastapi import FastAPI, APIRouter, Depends, HTTPException, BackgroundTasks
from uuid import UUID
from app.application.user.AuthenticationDTO import RegisterUserRequestDTO
from app.application.user.otp.OtpDTO import ValidateOtpRequestDTO
from app.infrastructure.dependencies import Dependencies, get_global_deps

app = FastAPI(title="Authentication Service")

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register")
async def register_user(
    request: RegisterUserRequestDTO,
    background_tasks: BackgroundTasks,
    deps: Dependencies = Depends(get_global_deps)
):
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
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/verify-registration")
async def verify_registration(
    user_id: UUID,
    session_id: UUID,
    otp_code: str,
    device_fingerprint: str = None,
    deps: Dependencies = Depends(get_global_deps)
):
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
    device_fingerprint: str = None,
    ip_address: str = None,
    deps: Dependencies = Depends(get_global_deps)
):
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

async def send_welcome_notification(user_id: UUID, email: str = None, phone: str = None):
    """
    Background task untuk send welcome notification
    """
    # Implementasi send email/SMS welcome
    pass

app.include_router(router)