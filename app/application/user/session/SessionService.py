from uuid import UUID
import asyncio
from app.application.user.session.ISessionRepository import ISessionRepository
from app.application.user.otp import OtpCodeFactory
from app.application.user.session.SessionFactory import SessionFactory
from app.application.utils.DateTime import DateTimeProtocol
from app.domain.session.SessionDomain import SessionDomain
from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose
from app.application.user.session.SessionDTO import CreateOtpSessionRequestDTO, SessionResponseDTO

class SessionService:
    def __init__(
        self,
        session_repo: ISessionRepository,
        otp_factory: OtpCodeFactory,    # INJECT
        session_factory: SessionFactory, # INJECT
        datetime_utils: DateTimeProtocol
    ):
        self._repo = session_repo
        self._otp_factory = otp_factory
        self._session_factory = session_factory
        self._date_utils = datetime_utils

    async def initiate_otp(self, request: CreateOtpSessionRequestDTO) -> SessionResponseDTO:
        current_time = self._date_utils.now_utc()
        delivery_method = OtpDeliveryMethod(request.provider_target)
        purpose = OtpPurpose(request.purpose)

        # Offload CPU-intensive OTP generation (hashing) to thread
        otp_entity, raw_code = await asyncio.to_thread(
            self._otp_factory.create,
            user_id=request.user_id,
            delivery_target=request.provider_target,
            delivery_method=delivery_method,
            purpose=purpose,
            current_time=current_time
        )
        session_domain = SessionDomain.from_otp_created(
            otp_entity=otp_entity,
            identifier=request.device_fingerprint,
            ip_address=request.ip_address
        )

        await self._repo.save(session_domain)

        return SessionResponseDTO(
            session_id=session_domain.id,
            otp_code=raw_code,
            expires_at=session_domain.expired_at,
            status=session_domain.status,
            type=session_domain.session_type,
            is_authenticated=False
        )

    async def create_authenticated_session(self, user_id: UUID, device_info: str, ip_address: str):
        current_time = self._date_utils.now_utc()
        
        # Offload CPU-intensive session creation (hashing refresh token) to thread
        auth_session_entity, auth_response_dto = await asyncio.to_thread(
            self._session_factory.create,
            user_id=user_id,
            device_info=device_info,
            ip_address=ip_address,
            current_time=current_time
        )

        session_domain = SessionDomain.from_auth_created(
            auth_session=auth_session_entity,
            device_fingerprint="generated_or_passed_fp" # TODO: will accepting hash fingerprint user
        )

        await self._repo.save(session_domain)

        return auth_response_dto
