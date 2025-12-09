import enum
import uuid
from datetime import datetime, timezone  # <--- Importe timezone
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from db.models.user import User


class VerificationStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class InstructorProfile(Base):
    __tablename__: str = "instructor_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    bio: Mapped[str | None] = mapped_column(String(500), nullable=True)
    city: Mapped[str] = mapped_column(String(120), index=True)
    price_per_hour: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    has_own_car: Mapped[bool] = mapped_column(Boolean, default=False)
    accepts_student_car: Mapped[bool] = mapped_column(Boolean, default=False)

    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus), default=VerificationStatus.PENDING, index=True
    )

    safety_score: Mapped[float] = mapped_column(Numeric(5, 2), default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # CORREÇÃO 1: Mapped["User"] agora funciona porque importamos User no TYPE_CHECKING
    user: Mapped["User"] = relationship(
        "User", backref="instructor_profile", lazy="joined"
    )

    # CORREÇÃO 2: tuple[Any, ...]
    # Dizemos ao Python: "Isso é uma tupla contendo uma sequência de qualquer coisa"
    __table_args__: tuple[object, ...] = (
        UniqueConstraint("user_id", name="uq_instructor_profile_user"),
        Index(
            "ix_instructor_city_status_score",
            "city",
            "verification_status",
            "safety_score",
        ),
    )


class DocumentType(str, enum.Enum):
    ID = "ID"
    CREDENTIAL = "CREDENTIAL"
    OTHER = "OTHER"


class DocumentStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class InstructorDocument(Base):
    __tablename__: str = "instructor_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    instructor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("instructor_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    doc_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType))
    file_url: Mapped[str] = mapped_column(String(600))

    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus), default=DocumentStatus.PENDING, index=True
    )

    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    instructor: Mapped["InstructorProfile"] = relationship(
        "InstructorProfile", backref="documents", lazy="joined"
    )
