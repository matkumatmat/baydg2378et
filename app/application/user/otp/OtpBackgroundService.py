import structlog
from typing import TYPE_CHECKING
from app.application.user.otp.OtpDTO import SendOtpRequestDTO

if TYPE_CHECKING:
    from app.infrastructure.dependencies import Dependencies

logger = structlog.get_logger()


async def send_otp_background_task(deps: "Dependencies", request: SendOtpRequestDTO) -> None:
    """
    Executes OTP sending within its own database session scope.
    This prevents 'Session is closed' errors when running in FastAPI BackgroundTasks.
    """
    try:
        async with deps.get_otp_service_scope() as otp_service:
            await otp_service.send_otp(request)
    except Exception as e:
        # Log the error since background tasks can't raise directly to the client
        logger.exception("Failed to send OTP in background task", error=str(e), recipient=request.provider_value)
