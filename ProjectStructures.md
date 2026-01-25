.
├── app
│   ├── application
│   │   ├── service
│   │   ├── user
│   │   │   ├── login
│   │   │   ├── notification
│   │   │   │   ├── INotificationService.py
│   │   │   │   └── NotificationDTO.py
│   │   │   ├── otp
│   │   │   │   ├── IOtpCodeRepository.py
│   │   │   │   ├── IOtpManagement.py
│   │   │   │   ├── IOtpStorage.py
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
│   │   │   │   └── SessionService.py
│   │   │   └── AuthenticationDTO.py
│   │   └── utils
│   │       ├── Cryptography.py
│   │       ├── DateTime.py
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
│   │   │   └── repository
│   │   │       ├── DatabaseOtpCodeRepository.py
│   │   │       ├── DatabaseSessionRepository.py
│   │   │       ├── RedisOtpStorage.py
│   │   │       └── RedisSessionRepository.py
│   │   └── dependencies
│   │       └── Dependencies.py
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
│   │   │   └── service
│   │   │       ├── TestOtpService.py
│   │   │       ├── TestSessionService.py
│   │   │       └── TestUserRegistrationService.py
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
├── app-logic.md
├── architecture.md
├── openapi.json
├── poetry.lock
├── pyproject.toml
└── pytest.ini

46 directories, 99 files
