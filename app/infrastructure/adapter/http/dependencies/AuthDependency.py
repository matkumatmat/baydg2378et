from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from uuid import UUID
import jwt

from app.infrastructure.dependencies import get_global_deps, Dependencies
from app.application.authentication.token.ITokenService import ITokenService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user_token_payload(
    token: str = Depends(oauth2_scheme),
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    """
    Validates JWT token and returns payload (user_id, session_id).
    """
    # Use sync factory to avoid overhead if DB not needed for validation
    token_service = deps.get_token_service_sync()

    payload = token_service.validate_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload
