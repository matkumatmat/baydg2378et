from enum import Enum


class EnvirontmentType(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class SessionStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


class SessionType(str, Enum):
    AUTHENTICATED = "authenticated"
    ANONYMOUS = "anonymous"
    SERVICE = "service"
    REQUEST = "request"


class AuthProviderType(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    OAUTH2_GOOGLE = "oauth2_google"


class BillingCycle(str, Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"
    LIFETIME = "lifetime"
    CUSTOM = "custom"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class ServiceStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DEPRECATED = "deprecated"


class ServiceTier(str, Enum):
    STANDARD = "standard"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class UserPlanStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class OtpDeliveryMethod(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class OtpPurpose(str, Enum):
    REGISTRATION = "registration"
    LOGIN = "login"
    PASSWORD_RESET = "password_reset"
    VERIFICATION = "verification"
    EMAIL_UPDATE = "email_update"
    PHONE_UPDATE = "phone_update"


class DatabaseOperation(str, Enum):
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class UserBehaviorAction(str, Enum):
    LOGIN_ATTEMPT = "login_attempt"
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    TOKEN_REFRESH = "token_refresh"
    QUOTA_CHECK = "quota_check"
    ACCESS_DENIED = "access_denied"
    LOGOUT = "logout"
    PASSWORD_RESET_REQUEST = "password_reset_request"
    PASSWORD_RESET_SUCCESS = "password_reset_success"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class BalanceTransactionType(str, Enum):
    CREDIT = "credit"
    DEBIT = "debit"


class QuotaResetPeriod(str, Enum):
    DAILY = "daily"
    MONTHLY = "monthly"
    YEARLY = "yearly"
    LIFETIME = "lifetime"


class OtpOperation(str, Enum):
    SEND = "send_otp"
    RESEND = "resend_otp"
    VALIDATE = "validate_otp"


class UserRole(str, Enum):
    USER = "USER"
    ADMIN = "ADMIN"
