"""Security primitives: password hashing, JWT issuance/verification, RBAC."""
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


class Role(StrEnum):
    """Role hierarchy for role-based access control."""

    ADMIN = "admin"
    COMMANDER = "commander"      # Emergency command center
    OPERATOR = "operator"        # Operations dashboard
    VOLUNTEER = "volunteer"      # Volunteer copilot
    FAN = "fan"                  # Fan assistant


ROLE_HIERARCHY: dict[Role, int] = {
    Role.FAN: 0,
    Role.VOLUNTEER: 1,
    Role.OPERATOR: 2,
    Role.COMMANDER: 3,
    Role.ADMIN: 4,
}


class TokenPayload(BaseModel):
    sub: str
    role: Role
    exp: int
    type: str = "access"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(subject: str, role: Role, expires_delta: timedelta, token_type: str = "access") -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + expires_delta
    payload = {"sub": subject, "role": role.value, "exp": expire, "type": token_type}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str, role: Role) -> str:
    settings = get_settings()
    return create_token(subject, role, timedelta(minutes=settings.access_token_expire_minutes))


def create_refresh_token(subject: str, role: Role) -> str:
    settings = get_settings()
    return create_token(subject, role, timedelta(days=settings.refresh_token_expire_days), "refresh")


def decode_token(token: str) -> TokenPayload:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return TokenPayload(**payload)
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> TokenPayload:
    payload = decode_token(token)
    if payload.type != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token required")
    return payload


def require_role(minimum: Role):
    """Dependency factory enforcing a minimum role in the hierarchy."""

    async def checker(user: Annotated[TokenPayload, Depends(get_current_user)]) -> TokenPayload:
        if ROLE_HIERARCHY[user.role] < ROLE_HIERARCHY[minimum]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{minimum.value}' or higher",
            )
        return user

    return checker


def require_any_role(roles: list[Role]):
    """Dependency factory enforcing membership in an explicit role set."""

    async def checker(user: Annotated[TokenPayload, Depends(get_current_user)]) -> TokenPayload:
        if user.role not in roles and user.role != Role.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user

    return checker
