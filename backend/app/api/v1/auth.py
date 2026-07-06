"""Authentication endpoints: register, login, refresh, profile."""
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DbDep
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    Role,
    TokenPayload,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models import User
from app.repositories.incidents import AuditRepository
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(payload: RegisterRequest, db: DbDep) -> User:
    repo = UserRepository(db)
    if await repo.get_by_email(payload.email):
        raise ConflictError("An account with this email already exists")
    # Privileged roles are provisioned by admins via seed/ops tooling, never self-signup.
    role = payload.role if payload.role in (Role.FAN, Role.VOLUNTEER) else Role.FAN
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=role.value,
        preferred_language=payload.preferred_language,
    )
    await repo.add(user)
    await AuditRepository(db).record(user.email, "auth.register", f"user:{user.id}")
    return user


def _issue_tokens(user: User) -> TokenResponse:
    role = Role(user.role)
    return TokenResponse(
        access_token=create_access_token(user.email, role),
        refresh_token=create_refresh_token(user.email, role),
    )


@router.post("/login", response_model=TokenResponse)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbDep) -> TokenResponse:
    repo = UserRepository(db)
    user = await repo.get_by_email(form.username)
    if not user or not user.is_active or not verify_password(form.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    await AuditRepository(db).record(user.email, "auth.login", f"user:{user.id}")
    return _issue_tokens(user)


@router.post("/login/json", response_model=TokenResponse)
async def login_json(payload: LoginRequest, db: DbDep) -> TokenResponse:
    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)
    if not user or not user.is_active or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    await AuditRepository(db).record(user.email, "auth.login", f"user:{user.id}")
    return _issue_tokens(user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: DbDep) -> TokenResponse:
    token = decode_token(payload.refresh_token)
    if token.type != "refresh":
        raise UnauthorizedError("Refresh token required")
    user = await UserRepository(db).get_by_email(token.sub)
    if not user or not user.is_active:
        raise UnauthorizedError("Account is not active")
    return _issue_tokens(user)


@router.get("/me", response_model=UserResponse)
async def me(current: Annotated[TokenPayload, Depends(get_current_user)], db: DbDep) -> User:
    user = await UserRepository(db).get_by_email(current.sub)
    if not user:
        raise UnauthorizedError("Account no longer exists")
    return user
