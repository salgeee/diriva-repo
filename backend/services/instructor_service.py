##backend/services/instructor_service.py
import uuid  # <--- Importação necessária
from typing import cast  # <--- Import necessário

from db.models.instructor import (
    DocumentStatus,
    InstructorDocument,
    InstructorProfile,
    VerificationStatus,
)
from db.models.user import User, UserRole
from fastapi import HTTPException
from schemas.instructor import (
    InstructorDocumentCreate,
    InstructorProfileCreate,
    InstructorProfileUpdate,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def create_profile(
    db: AsyncSession, user: User, payload: InstructorProfileCreate
) -> InstructorProfile:
    if user.role != UserRole.INSTRUCTOR:
        raise HTTPException(
            status_code=403, detail="Only instructors can create profile"
        )

    existing = await db.execute(
        select(InstructorProfile).where(InstructorProfile.user_id == user.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Profile already exists")

    profile = InstructorProfile(
        user_id=user.id,
        bio=payload.bio,
        city=payload.city,
        price_per_hour=payload.price_per_hour,
        has_own_car=payload.has_own_car,
        accepts_student_car=payload.accepts_student_car,
        verification_status=VerificationStatus.PENDING,
        safety_score=0,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


async def update_profile(
    db: AsyncSession, user: User, payload: InstructorProfileUpdate
) -> InstructorProfile:
    if user.role != UserRole.INSTRUCTOR:
        raise HTTPException(
            status_code=403, detail="Only instructors can update profile"
        )

    result = await db.execute(
        select(InstructorProfile).where(InstructorProfile.user_id == user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    data = cast(dict[str, object], payload.model_dump(exclude_unset=True))

    for k, v in data.items():
        setattr(profile, k, v)

    # Segurança: mudanças de perfil não devem auto-aprovar verificação
    if profile.verification_status != VerificationStatus.PENDING:
        # opcionalmente, você pode voltar para PENDING caso mude campos críticos
        pass

    await db.commit()
    await db.refresh(profile)
    return profile


async def get_my_profile(db: AsyncSession, user: User) -> InstructorProfile:
    result = await db.execute(
        select(InstructorProfile).where(InstructorProfile.user_id == user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


async def get_profile_by_id(
    db: AsyncSession, instructor_id: uuid.UUID
) -> InstructorProfile:
    result = await db.execute(
        select(InstructorProfile).where(InstructorProfile.id == instructor_id)
    )
    profile = result.scalar_one_or_none()

    if not profile:
        raise HTTPException(status_code=404, detail="Instructor not found")

    return profile


async def add_document(
    db: AsyncSession, user: User, payload: InstructorDocumentCreate
) -> InstructorDocument:
    if user.role != UserRole.INSTRUCTOR:
        raise HTTPException(
            status_code=403, detail="Only instructors can add documents"
        )

    result = await db.execute(
        select(InstructorProfile).where(InstructorProfile.user_id == user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    doc = InstructorDocument(
        instructor_id=profile.id,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
        status=DocumentStatus.PENDING,  # regra do MVP
    )

    db.add(doc)

    # Segurança/Confiança:
    # Sempre que um doc novo entra, mantenha o status do instrutor como PENDING
    profile.verification_status = VerificationStatus.PENDING

    await db.commit()
    await db.refresh(doc)
    return doc
