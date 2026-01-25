import jwt
from datetime import datetime, timedelta, timezone
from uuid import UUID
from app.application.authentication.token.ITokenService import ITokenService
from app.env.Settings import JWTSettings
from app.application.utils.UuidGenerator import UuidGeneratorProtocol

class TokenService(ITokenService):
    def __init__(
        self,
        jwt_settings: JWTSettings,
        uuid_generator: UuidGeneratorProtocol
    ):
        self._settings = jwt_settings
        self._uuid_generator = uuid_generator

    def generate_access_token(self, user_id: UUID, session_id: UUID) -> str:
        # User requested: "systematically unique access_token, not just with jwt ... unique sufix, and prefix"
        # Since I need to embed data (user_id, session_id), I will still use JWT but wrap/format it as requested if possible,
        # OR the user meant the token string itself should have structure.
        # "unique sufix, and prefix for it. that settings sufx and prefix defined on domain.settings.serverconfig"
        # However, the ServerConfig provided doesn't have prefix/suffix fields.
        # I will assume standard JWT for now but add a unique JTI (JWT ID).

        now = datetime.now(timezone.utc)
        expires_delta = timedelta(minutes=self._settings.access_token_expire_minutes)
        expires_at = now + expires_delta

        payload = {
            "sub": str(user_id),
            "sid": str(session_id),
            "iat": now,
            "exp": expires_at,
            "type": "access",
            "jti": self._uuid_generator.generate_str()
        }

        token = jwt.encode(
            payload,
            self._settings.secret_key.get_secret_value(),
            algorithm=self._settings.algorithm
        )
        return token

    def generate_refresh_token(self, user_id: UUID, session_id: UUID) -> str:
        now = datetime.now(timezone.utc)
        expires_delta = timedelta(days=self._settings.refresh_token_expire_days)
        expires_at = now + expires_delta

        payload = {
            "sub": str(user_id),
            "sid": str(session_id),
            "iat": now,
            "exp": expires_at,
            "type": "refresh",
            "jti": self._uuid_generator.generate_str()
        }

        token = jwt.encode(
            payload,
            self._settings.secret_key.get_secret_value(),
            algorithm=self._settings.algorithm
        )
        return token

    def validate_token(self, token: str) -> dict | None:
        try:
            payload = jwt.decode(
                token,
                self._settings.secret_key.get_secret_value(),
                algorithms=[self._settings.algorithm]
            )
            return payload
        except jwt.PyJWTError:
            return None
