from core.config import settings
from core.rate_limit import limiter
from core.security import hash_token
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from services.auth_service import (
    authenticate_user,
    create_refresh_session,
    issue_tokens,
    register_user,
    revoke_refresh_session,
    rotate_refresh,
)
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookies(response: Response, access: str, refresh: str):
    response.set_cookie(
        settings.ACCESS_COOKIE_NAME,
        access,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME,
        refresh,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/auth",
    )


def _clear_auth_cookies(response: Response):
    response.delete_cookie(settings.ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(settings.REFRESH_COOKIE_NAME, path="/auth")


@router.post("/register", response_model=AuthResponse)
@limiter.limit("5/minute")
async def register(
    request: Request,
    payload: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    user = await register_user(
        db,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        password=payload.password,
        cpf=payload.cpf,
        role=payload.role,
    )

    access, refresh = issue_tokens(user)
    await create_refresh_session(db, user, refresh)
    _set_auth_cookies(response, access, refresh)

    return AuthResponse(user_id=str(user.id), role=user.role.value)


@router.post("/login", response_model=AuthResponse)
@limiter.limit("10/minute")
async def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    user = await authenticate_user(db, payload.email, payload.password)

    access, refresh = issue_tokens(user)
    await create_refresh_session(db, user, refresh)
    _set_auth_cookies(response, access, refresh)

    return AuthResponse(user_id=str(user.id), role=user.role.value)


@router.post("/refresh", response_model=AuthResponse)
@limiter.limit("10/minute")
async def refresh(
    request: Request, response: Response, db: AsyncSession = Depends(get_db)
):
    refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not refresh_token:
        _clear_auth_cookies(response)
        raise HTTPException(status_code=401, detail="Not authenticated")

    user, access, new_refresh = await rotate_refresh(db, refresh_token)
    _set_auth_cookies(response, access, new_refresh)

    return AuthResponse(user_id=str(user.id), role=user.role.value)


@router.post("/logout")
@limiter.limit("20/minute")
async def logout(
    request: Request, response: Response, db: AsyncSession = Depends(get_db)
):
    refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if refresh_token:
        await revoke_refresh_session(db, hash_token(refresh_token))

    _clear_auth_cookies(response)
    return {"ok": True}
