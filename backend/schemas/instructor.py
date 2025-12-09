from datetime import datetime  # Recomendado para datas
from typing import ClassVar
from uuid import UUID  # <--- ADICIONE ESTE IMPORT IMPORTANTE

from db.models.instructor import DocumentType
from pydantic import BaseModel, ConfigDict, Field


class InstructorProfileCreate(BaseModel):
    bio: str | None = Field(default=None, max_length=500)
    city: str = Field(min_length=2, max_length=120)
    price_per_hour: float = Field(ge=0, le=1000)
    has_own_car: bool = False
    accepts_student_car: bool = False


class InstructorProfileUpdate(BaseModel):
    bio: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, min_length=2, max_length=120)
    price_per_hour: float | None = Field(default=None, ge=0, le=1000)
    has_own_car: bool | None = None
    accepts_student_car: bool | None = None


class InstructorProfilePublic(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID

    bio: str | None
    city: str
    price_per_hour: float
    has_own_car: bool
    accepts_student_car: bool
    verification_status: str
    safety_score: float


class InstructorDocumentCreate(BaseModel):
    doc_type: DocumentType
    file_url: str = Field(min_length=10, max_length=600)


class InstructorDocumentPublic(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)

    id: UUID
    instructor_id: UUID

    doc_type: str
    file_url: str
    status: str
    created_at: str | datetime
