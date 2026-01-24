from datetime import datetime
from uuid import UUID

from app.application.user.AuthenticationDTO import AuthenticationResponseDTO
from app.domain.authorization.Session import Session
from app.domain.authorization.TokenPolicy import TokenPolicy
from app.application.utils.Cryptography import Salter
from app.application.utils.DateTime import DateTimeProtocol
from app.shared.TokenGenerator import ITokenGenerator
from app.application.utils.UuidGenerator import UuidGeneratorProtocol


class SessionFactory:
    def __init__(
        self,
        token_generator: ITokenGenerator,
        salter: Salter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_converter: DateTimeProtocol,
        token_policy: TokenPolicy,
    ):
        self.token_generator = token_generator
        self.salter = salter
        self.uuid_generator = uuid_generator
        self.datetime_converter = datetime_converter
        self.token_policy = token_policy

    def create(
        self,
        user_id: UUID,
        device_info: str,
        ip_address: str,
        current_time: datetime,
    ) -> tuple[Session, AuthenticationResponseDTO]:
        session_id = self.uuid_generator.generate()

        access_token_payload = {
            "user_id": str(user_id),
            "session_id": str(session_id),
            "type": "access"
        }
        access_token = self.token_generator.generate(
            access_token_payload,
            expires_delta=self.token_policy.get_access_token_expiry()
        )

        refresh_token_payload = {
            "user_id": str(user_id),
            "session_id": str(session_id),
            "type": "refresh"
        }
        refresh_token = self.token_generator.generate(
            refresh_token_payload,
            expires_delta=self.token_policy.get_refresh_token_expiry()
        )

        refresh_token_hash = self.salter.hash_password(refresh_token)

        expires_at = self.datetime_converter.add_timedelta(
            current_time,
            self.token_policy.get_refresh_token_expiry()
        )

        session = Session(
            id=session_id,
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            device_info=device_info,
            ip_address=ip_address,
            expires_at=expires_at,
            revoked_at=None,
            created_at=current_time,
        )

        result = AuthenticationResponseDTO(
            user_id=user_id,
            session_id=session_id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.token_policy.get_access_token_expiry_seconds(),
            token_type="Bearer",
        )

        return session, result
