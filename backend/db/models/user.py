# back-end/db/models/user.py
import enum
import uuid
from datetime import datetime, timezone  # <--- Importe timezone

from sqlalchemy import DateTime, Enum, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

# Certifique-se que o caminho do import bata com sua estrutura de pastas
from db.base import Base


class UserRole(str, enum.Enum):
    STUDENT = "STUDENT"
    INSTRUCTOR = "INSTRUCTOR"
    ADMIN = "ADMIN"
    OPS_RISK = "OPS_RISK"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)

    password_hash: Mapped[str] = mapped_column(String(255))

    # Segurança LGPD:
    # O unique=True no hash garante que não tenhamos dois usuários com mesmo CPF
    # sem precisar salvar o CPF real.
    cpf_hash: Mapped[str | None] = mapped_column(
        String(128), unique=True, nullable=True
    )
    cpf_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)

    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.STUDENT)

    # CORREÇÃO DE SEGURANÇA (Timezone Aware):
    # Usar lambda garante que o tempo seja capturado no momento da inserção
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),  # Atualiza data ao editar
    )

    __table_args__ = (Index("ix_users_role", "role"),)
