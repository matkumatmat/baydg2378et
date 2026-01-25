import secrets
import string
from datetime import datetime
from uuid import UUID

from app.domain.authentication.Otp import OtpCode, OtpPolicy
from app.domain.factory.object.ValueObject import OtpDeliveryMethod, OtpPurpose
from app.application.utils.Cryptography import Salter
from app.application.utils.DateTime import DateTimeProtocol
from app.application.utils.UuidGenerator import UuidGeneratorProtocol


class OtpCodeFactory:
    def __init__(
        self,
        salter: Salter,
        uuid_generator: UuidGeneratorProtocol,
        datetime_converter: DateTimeProtocol,
        otp_policy: OtpPolicy,
    ):
        self.salter = salter
        self.uuid_generator = uuid_generator
        self.datetime_converter = datetime_converter
        self.otp_policy = otp_policy

    def create(
        self,
        user_id: UUID | None,
        delivery_target: str,
        delivery_method: OtpDeliveryMethod,
        purpose: OtpPurpose,
        current_time: datetime,
    ) -> tuple[OtpCode, str]:
        raw_code = ''.join(
            secrets.choice(string.digits)
            for _ in range(self.otp_policy.get_code_length())
        )

        code_hash = self.salter.hash_password(raw_code)

        expires_at = self.datetime_converter.add_timedelta(
            current_time,
            self.otp_policy.get_expiry_timedelta()
        )

        otp_entity = OtpCode(
            id=self.uuid_generator.generate(),
            user_id=user_id,
            original_code=raw_code,
            code_hash=code_hash,
            delivery_method=delivery_method,
            delivery_target=delivery_target,
            purpose=purpose,
            expired_at=expires_at,
            updated_at=current_time,
            is_used=False,
            used_at=None,
            created_at=current_time,
            identifier=None
        )

        return otp_entity, raw_code
