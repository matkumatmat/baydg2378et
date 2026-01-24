from http import HTTPStatus

from app.domain.factory.exception.BaseException import DomainError


class AuthenticationException(DomainError):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            status_code=HTTPStatus.UNAUTHORIZED,
        )


class InvalidCredentialsException(DomainError):
    def __init__(self):
        super().__init__(
            message="Invalid credentials provided",
            status_code=HTTPStatus.UNAUTHORIZED,
        )


class TokenExpiredException(DomainError):
    def __init__(self):
        super().__init__(
            message="Token has expired",
            status_code=HTTPStatus.UNAUTHORIZED,
        )


class TokenInvalidException(DomainError):
    def __init__(self, reason: str = "Token is invalid"):
        super().__init__(
            message=reason,
            status_code=HTTPStatus.UNAUTHORIZED,
        )


class SessionNotFoundException(DomainError):
    def __init__(self, session_id: str):
        super().__init__(
            message="Session not found",
            status_code=HTTPStatus.UNAUTHORIZED,
            details={"session_id": session_id},
        )


class SessionExpiredException(DomainError):
    def __init__(self, session_id: str):
        super().__init__(
            message="Session has expired",
            status_code=HTTPStatus.UNAUTHORIZED,
            details={"session_id": session_id},
        )


class SessionInactiveException(DomainError):
    def __init__(self, session_id: str):
        super().__init__(
            message="Session is inactive",
            status_code=HTTPStatus.UNAUTHORIZED,
            details={"session_id": session_id},
        )
