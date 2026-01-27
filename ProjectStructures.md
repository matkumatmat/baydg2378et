.
├── alembic
│   ├── versions
│   │   └── 8b4b74f747af_initial_migration_create_all_tables.py
│   ├── README
│   ├── env.py
│   └── script.py.mako
├── app
│   ├── application
│   │   ├── authentication
│   │   │   ├── token
│   │   │   │   ├── ITokenService.py
│   │   │   │   ├── TokenService.py
│   │   │   │   └── __init__.py
│   │   │   └── __init__.py
│   │   ├── service
│   │   ├── user
│   │   │   ├── login
│   │   │   │   ├── ILoginUser.py
│   │   │   │   ├── LoginDTO.py
│   │   │   │   ├── UserLoginService.py
│   │   │   │   └── __init__.py
│   │   │   ├── notification
│   │   │   │   ├── INotificationService.py
│   │   │   │   └── NotificationDTO.py
│   │   │   ├── otp
│   │   │   │   ├── IOtpCodeRepository.py
│   │   │   │   ├── IOtpManagement.py
│   │   │   │   ├── IOtpStorage.py
│   │   │   │   ├── OtpBackgroundService.py
│   │   │   │   ├── OtpCodeFactory.py
│   │   │   │   ├── OtpDTO.py
│   │   │   │   ├── OtpRateLimiter.py
│   │   │   │   └── OtpService.py
│   │   │   ├── register
│   │   │   │   ├── IRegisterUser.py
│   │   │   │   └── UserRegistrationService.py
│   │   │   ├── report
│   │   │   ├── repository
│   │   │   │   └── IUserRepository.py
│   │   │   ├── session
│   │   │   │   ├── ISessionRepository.py
│   │   │   │   ├── ISessionStorage.py
│   │   │   │   ├── SessionDTO.py
│   │   │   │   ├── SessionFactory.py
│   │   │   │   ├── SessionLookupService.py
│   │   │   │   └── SessionService.py
│   │   │   ├── session_management
│   │   │   │   ├── IUserSessionManagement.py
│   │   │   │   ├── UserSessionManagementService.py
│   │   │   │   └── __init__.py
│   │   │   └── AuthenticationDTO.py
│   │   └── utils
│   │       ├── Cryptography.py
│   │       ├── DateTime.py
│   │       ├── NetworkUtils.py
│   │       └── UuidGenerator.py
│   ├── background
│   │   └── CleanUpService.py
│   ├── config
│   │   ├── database
│   │   │   ├── DatabaseConnection.py
│   │   │   └── UnitOfWork.py
│   │   ├── redis
│   │   │   └── RedisConnection.py
│   │   ├── server
│   │   └── SettingsLoader.py
│   ├── domain
│   │   ├── access
│   │   │   ├── QuotaUsage.py
│   │   │   ├── RateLimitTracker.py
│   │   │   └── ServiceAccessLog.py
│   │   ├── authentication
│   │   │   ├── AuthProvider.py
│   │   │   ├── Otp.py
│   │   │   └── User.py
│   │   ├── authorization
│   │   │   ├── Permission.py
│   │   │   ├── Session.py
│   │   │   └── TokenPolicy.py
│   │   ├── balance
│   │   │   ├── BalanceTransaction.py
│   │   │   └── UserBalance.py
│   │   ├── factory
│   │   │   ├── exception
│   │   │   │   ├── AuthenticationExceptions.py
│   │   │   │   ├── AuthorizationExceptions.py
│   │   │   │   ├── BaseException.py
│   │   │   │   ├── RateLimitExceptions.py
│   │   │   │   └── UserExceptions.py
│   │   │   ├── log
│   │   │   │   ├── DatabaseTransactionLog.py
│   │   │   │   ├── ExternalTransactionLog.py
│   │   │   │   └── UserBehaviorLog.py
│   │   │   ├── object
│   │   │   │   └── ValueObject.py
│   │   │   └── utils
│   │   ├── payment
│   │   │   ├── Invoice.py
│   │   │   ├── Payment.py
│   │   │   └── PaymentMethod.py
│   │   ├── service
│   │   │   ├── ApiKey.py
│   │   │   ├── Plan.py
│   │   │   ├── Service.py
│   │   │   ├── ServiceConfiguration.py
│   │   │   ├── ServiceRegistry.py
│   │   │   └── UserPlan.py
│   │   ├── session
│   │   │   └── SessionDomain.py
│   │   └── settings
│   │       └── ServerConfig.py
│   ├── infrastructure
│   │   ├── adapter
│   │   │   ├── http
│   │   │   │   ├── dependencies
│   │   │   │   │   ├── AuthDependency.py
│   │   │   │   │   └── __init__.py
│   │   │   │   └── AuthenticationController.py
│   │   │   └── repository
│   │   │       ├── DatabaseOtpCodeRepository.py
│   │   │       ├── DatabaseSessionRepository.py
│   │   │       ├── DatabaseUserRepository.py
│   │   │       ├── RedisOtpStorage.py
│   │   │       └── RedisSessionRepository.py
│   │   ├── dependencies
│   │   │   ├── Dependencies.py
│   │   │   └── __init__.py
│   │   ├── notification
│   │   │   ├── LoggingNotificationService.py
│   │   │   └── RedisStreamNotificationService.py
│   │   └── orm
│   │       ├── models
│   │       │   ├── OtpCodeModel.py
│   │       │   ├── SessionModel.py
│   │       │   ├── UserModel.py
│   │       │   └── __init__.py
│   │       └── Base.py
│   ├── shared
│   │   ├── ContactValidator.py
│   │   ├── Exceptions.py
│   │   ├── ServiceAccessEncryptor.py
│   │   └── TokenGenerator.py
│   ├── tests
│   │   ├── e2e
│   │   ├── integration
│   │   │   ├── TestLoginFlow.py
│   │   │   ├── TestOtpProtocol.py
│   │   │   ├── TestQuotaAndRateLimit.py
│   │   │   ├── TestRegistrationFlow.py
│   │   │   └── TestUserServiceRegistration.py
│   │   ├── unit
│   │   │   ├── domain
│   │   │   │   ├── TestPayment.py
│   │   │   │   ├── TestQuotaUsage.py
│   │   │   │   ├── TestRateLimitTracker.py
│   │   │   │   └── TestUserBalance.py
│   │   │   ├── dto
│   │   │   │   ├── TestBalanceDTO.py
│   │   │   │   ├── TestOtpDTO.py
│   │   │   │   └── TestPaymentDTO.py
│   │   │   ├── infrastructure
│   │   │   │   ├── TestLoggingNotificationService.py
│   │   │   │   └── TestSessionLookupService.py
│   │   │   ├── login
│   │   │   │   └── TestUserLoginService.py
│   │   │   └── service
│   │   │       ├── TestOtpService.py
│   │   │       ├── TestSessionService.py
│   │   │       ├── TestUserRegistrationService.py
│   │   │       └── verify_otp_persistence.py
│   │   └── conftest.py
│   └── main.py
├── scripts
│   ├── gen_structures.sh
│   ├── init_db.py
│   ├── quickstart.sh
│   ├── run_development_mode.sh
│   ├── run_production_mode.sh
│   ├── seed_database.py
│   └── test_requests.sh
├── ProjectStructures.json
├── ProjectStructures.md
├── README.md
├── alembic.ini
├── app-logic.md
├── architecture.md
├── openapi.json
├── poetry.lock
├── pyproject.toml
└── pytest.ini

57 directories, 134 files
