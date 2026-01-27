from app.config.database.DatabaseConnection import AsyncPostgresConnection
from app.config.database.UnitOfWork import SQLAlchemyUnitOfWork
from app.config.redis.RedisConnection import RedisConnection
from app.application.utils.DateTime import DateTimeConverter
from app.application.utils.Cryptography import Salter
from app.application.utils.UuidGenerator import UuidGenerator

# OTP Dependencies
from app.infrastructure.adapter.repository.RedisOtpStorage import RedisOtpStorage
from app.infrastructure.adapter.repository.DatabaseOtpCodeRepository import DatabaseOtpCodeRepository
from app.application.user.otp.OtpCodeFactory import OtpCodeFactory
from app.application.user.otp.OtpRateLimiter import OtpRateLimiter
from app.application.user.otp.OtpService import OtpService

# Session Dependencies
from app.infrastructure.adapter.repository.RedisSessionRepository import RedisSessionRepository
from app.infrastructure.adapter.repository.DatabaseSessionRepository import DatabaseSessionRepository
from app.application.user.session.SessionLookupService import SessionLookupService
from app.application.user.session_management.UserSessionManagementService import UserSessionManagementService

# User Dependencies
from app.infrastructure.adapter.repository.DatabaseUserRepository import DatabaseUserRepository
from app.application.user.register.UserRegistrationService import UserRegistrationService
from app.application.user.login.UserLoginService import UserLoginService
from app.application.user.forget_password.UserForgetPasswordService import UserForgetPasswordService

# Auth Dependencies
from app.application.authentication.token.TokenService import TokenService

# Notification Dependencies
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from app.infrastructure.notification.LoggingNotificationService import LoggingNotificationService

# Profile Dependencies
from app.application.user.profile.UserProfileService import UserProfileService

class Dependencies:
    def __init__(self, settings):
        self.settings = settings
        self.db_connection = None
        self.redis_connection = None
        
    async def initialize(self):
        # Initialize database
        self.db_connection = AsyncPostgresConnection(self.settings.database)
        await self.db_connection.initialize()
        
        # Initialize Redis
        self.redis_connection = RedisConnection(self.settings.redis)
        await self.redis_connection.initialize()
    
    def get_token_service_sync(self) -> TokenService:
        """Lightweight sync factory for TokenService (no DB needed)"""
        uuid_generator = UuidGenerator()
        return TokenService(self.settings.jwt, uuid_generator)

    async def get_user_session_management_service(self) -> UserSessionManagementService:
        """Factory method for User Session Management Service"""
        async for session in self.db_connection.get_session():
            session_lookup_service = await self._create_session_lookup_service(session)
            uow = SQLAlchemyUnitOfWork(session)

            return UserSessionManagementService(
                session_repository=session_lookup_service,
                uow=uow
            )

    async def get_user_registration_service(self) -> UserRegistrationService:
        """Factory method for User Registration Service"""
        async for session in self.db_connection.get_session():
            user_repository = DatabaseUserRepository(session)
            password_hasher = Salter(self.settings.crypto.password_salt.get_secret_value())
            uuid_generator = UuidGenerator()
            datetime_utils = DateTimeConverter()
            otp_service = await self._create_otp_service(session)
            session_lookup_service = await self._create_session_lookup_service(session)
            uow = SQLAlchemyUnitOfWork(session)
            
            return UserRegistrationService(
                user_repository=user_repository,
                session_repository=session_lookup_service,
                otp_service=otp_service,
                password_hasher=password_hasher,
                uuid_generator=uuid_generator,
                datetime_utils=datetime_utils,
                uow=uow
            )

    async def get_user_login_service(self) -> UserLoginService:
        """Factory method for User Login Service"""
        async for session in self.db_connection.get_session():
            user_repository = DatabaseUserRepository(session)
            session_lookup_service = await self._create_session_lookup_service(session)
            otp_service = await self._create_otp_service(session)
            
            uuid_generator = UuidGenerator()
            token_service = TokenService(self.settings.jwt, uuid_generator)
            password_hasher = Salter(self.settings.crypto.password_salt.get_secret_value())
            datetime_utils = DateTimeConverter()
            uow = SQLAlchemyUnitOfWork(session)
            
            return UserLoginService(
                user_repository=user_repository,
                session_repository=session_lookup_service,
                otp_service=otp_service,
                token_service=token_service,
                password_hasher=password_hasher,
                uuid_generator=uuid_generator,
                datetime_utils=datetime_utils,
                uow=uow
            )

    async def get_user_forget_password_service(self) -> UserForgetPasswordService:
        """Factory method for User Forget Password Service"""
        async for session in self.db_connection.get_session():
            user_repository = DatabaseUserRepository(session)
            session_lookup_service = await self._create_session_lookup_service(session)
            otp_service = await self._create_otp_service(session)

            password_hasher = Salter(self.settings.crypto.password_salt.get_secret_value())
            uuid_generator = UuidGenerator()
            datetime_utils = DateTimeConverter()
            uow = SQLAlchemyUnitOfWork(session)

            return UserForgetPasswordService(
                user_repository=user_repository,
                session_repository=session_lookup_service,
                otp_service=otp_service,
                password_hasher=password_hasher,
                uuid_generator=uuid_generator,
                datetime_utils=datetime_utils,
                uow=uow
            )

    async def get_user_profile_service(self) -> UserProfileService:
        async for session in self.db_connection.get_session():
            user_repository = DatabaseUserRepository(session)
            otp_service = await self._create_otp_service(session)
            session_lookup_service = await self._create_session_lookup_service(session)
            session_management_service = await self.get_user_session_management_service()
            password_hasher = Salter(self.settings.crypto.password_salt.get_secret_value())
            uuid_generator = UuidGenerator()
            datetime_utils = DateTimeConverter()
            uow = SQLAlchemyUnitOfWork(session)

            return UserProfileService(
                user_repository=user_repository,
                otp_service=otp_service,
                session_repository=session_lookup_service,
                session_management_service=session_management_service,
                password_hasher=password_hasher,
                uuid_generator=uuid_generator,
                datetime_utils=datetime_utils,
                uow=uow
            )

    @asynccontextmanager
    async def get_otp_service_scope(self) -> AsyncGenerator[OtpService, None]:
        """
        Provides an OtpService with its own isolated database session.
        Useful for background tasks where the request session is closed.
        """
        async for session in self.db_connection.get_session():
            service = await self._create_otp_service(session)
            try:
                yield service
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                # Session closed by generator in DatabaseConnection
                pass
    
    async def _create_otp_service(self, db_session) -> OtpService:
        """Helper to create OTP service"""
        # Get actual redis client
        redis_client = await self.redis_connection.get_client()
        redis_storage = RedisOtpStorage(redis_client)

        otp_repository = DatabaseOtpCodeRepository(db_session)
        salter = Salter(self.settings.crypto.password_salt.get_secret_value())
        uuid_generator = UuidGenerator()
        datetime_utils = DateTimeConverter()
        
        from app.domain.authentication.Otp import OtpPolicy
        otp_policy = OtpPolicy.default()
        
        otp_factory = OtpCodeFactory(
            salter=salter,
            uuid_generator=uuid_generator,
            datetime_converter=datetime_utils,
            otp_policy=otp_policy
        )
        
        otp_limiter = OtpRateLimiter(
            redis_client=redis_client,
            max_requests=3,
            window_seconds=900
        )
        
        notification_service = LoggingNotificationService()
        
        from app.application.user.otp.OtpService import OtpService
        return OtpService(
            storage=redis_storage,
            repository=otp_repository,
            factory=otp_factory,
            limiter=otp_limiter,
            datetime_utils=datetime_utils,
            notification_service=notification_service
        )
    
    async def _create_session_lookup_service(self, db_session):
        """Helper to create Session Lookup Service"""
        # Get actual redis client
        redis_client = await self.redis_connection.get_client()
        redis_session_repo = RedisSessionRepository(redis_client)

        db_session_repo = DatabaseSessionRepository(db_session)
        datetime_utils = DateTimeConverter()
        
        return SessionLookupService(
            redis_repo=redis_session_repo,
            db_repo=db_session_repo,
            datetime_utils=datetime_utils
        )
    
    async def cleanup(self):
        """Cleanup connections"""
        if self.db_connection:
            await self.db_connection.close()
        if self.redis_connection:
            await self.redis_connection.close()

# Global dependencies instance
_global_deps: Dependencies | None = None

async def get_global_deps() -> Dependencies:
    global _global_deps
    if _global_deps is None:
        from app.env.Settings import Settings
        settings = Settings() # Pydantic settings loads from env
        _global_deps = Dependencies(settings)
        await _global_deps.initialize()
    return _global_deps
