from datetime import datetime, timedelta, timezone

from core.config import settings
from core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    hash_cpf,
    hash_token,
    verify_password,
)
from db.models.refresh_session import RefreshSession
from db.models.user import User, UserRole
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def register_user(
    db: AsyncSession,
    *,
    name: str,
    email: str,
    phone: str | None,
    password: str,
    cpf: str | None,
    role: str | None,
) -> User:
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user_role = UserRole.STUDENT
    if role:
        try:
            user_role = UserRole(role)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid role")

    cpf_hash_val = None
    cpf_last4 = None
    if cpf:
        digits = "".join([c for c in cpf if c.isdigit()])
        if len(digits) != 11:
            raise HTTPException(status_code=400, detail="Invalid CPF")
        cpf_hash_val = hash_cpf(digits)
        cpf_last4 = digits[-4:]

        existing_cpf = await db.execute(
            select(User).where(User.cpf_hash == cpf_hash_val)
        )
        if existing_cpf.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="CPF already registered")

    user = User(
        name=name,
        email=email,
        phone=phone,
        password_hash=get_password_hash(password),
        cpf_hash=cpf_hash_val,
        cpf_last4=cpf_last4,
        role=user_role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user


async def create_refresh_session(
    db: AsyncSession, user: User, refresh_token: str
) -> RefreshSession:
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    session = RefreshSession(
        user_id=user.id, token_hash=hash_token(refresh_token), expires_at=expires_at
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def revoke_refresh_session(db: AsyncSession, token_hash_val: str):
    result = await db.execute(
        select(RefreshSession).where(RefreshSession.token_hash == token_hash_val)
    )
    session = result.scalar_one_or_none()
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        await db.commit()


async def rotate_refresh(db: AsyncSession, refresh_token: str) -> tuple[User, str, str]:
    token_hash_val = hash_token(refresh_token)

    result = await db.execute(
        select(RefreshSession).where(RefreshSession.token_hash == token_hash_val)
    )
    session = result.scalar_one_or_none()
    if not session or session.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Invalid refresh session")

    if session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh expired")

    result_user = await db.execute(select(User).where(User.id == session.user_id))
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    # Revoga o refresh atual
    session.revoked_at = datetime.now(timezone.utc)
    await db.commit()

    # Emite novos tokens
    access = create_access_token(str(user.id), user.role.value)
    new_refresh = create_refresh_token(str(user.id))
    _ = await create_refresh_session(db, user, new_refresh)

    return user, access, new_refresh


def issue_tokens(user: User) -> tuple[str, str]:
    access = create_access_token(str(user.id), user.role.value)
    refresh = create_refresh_token(str(user.id))
    return access, refresh
