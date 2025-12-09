import uuid
from typing import Annotated  # backend/api/routes/instructors.py

from core.deps import get_current_user, require_role
from db.models.instructor import InstructorProfile
from db.models.user import User, UserRole
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException  # Adicionado HTTPException
from schemas.instructor import (
    InstructorDocumentCreate,
    InstructorDocumentPublic,
    InstructorProfileCreate,
    InstructorProfilePublic,
    InstructorProfileUpdate,
)
from services.instructor_service import (
    add_document,
    create_profile,
    get_my_profile,
    update_profile,
)
from sqlalchemy import select  # Adicionado select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/instructors", tags=["instructors"])


@router.post("/profile", response_model=InstructorProfilePublic)
async def create_instructor_profile(
    payload: InstructorProfileCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_role(UserRole.INSTRUCTOR.value))],
) -> InstructorProfile:
    # O service retorna um InstructorProfile (Model), o FastAPI converte para Public (Schema)
    profile = await create_profile(db, user, payload)
    return profile


@router.patch("/profile", response_model=InstructorProfilePublic)
async def patch_instructor_profile(
    payload: InstructorProfileUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_role(UserRole.INSTRUCTOR.value))],
) -> InstructorProfile:
    profile = await update_profile(db, user, payload)
    return profile


@router.post("/documents", response_model=InstructorDocumentPublic)
async def upload_instructor_document(
    payload: InstructorDocumentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_role(UserRole.INSTRUCTOR.value))],
) -> InstructorProfile:
    doc = await add_document(db, user, payload)
    return doc


@router.get("/me", response_model=InstructorProfilePublic)
async def get_instructor_me(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> InstructorProfile:
    profile = await get_my_profile(db, user)
    return profile


@router.get("/{id}", response_model=InstructorProfilePublic)
async def get_instructor(
    id: uuid.UUID,  # Correção: Uso explícito de uuid.UUID
    db: Annotated[
        AsyncSession, Depends(get_db)
    ],  # Correção: Annotated para evitar call-in-default
) -> InstructorProfile:
    # Correção: O 'select' precisa ser importado do sqlalchemy
    query = select(InstructorProfile).where(InstructorProfile.id == id)

    result = await db.execute(query)

    # Dica de tipo explícita para o linter
    instructor: InstructorProfile | None = result.scalar_one_or_none()

    if instructor is None:
        raise HTTPException(status_code=404, detail="Instructor profile not found")

    return instructor
