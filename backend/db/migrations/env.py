import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path
from typing import cast  # <--- Necessário para resolver o reportAny

from alembic import context
from core.config import settings
from db.base import Base
from db.models.instructor import InstructorDocument, InstructorProfile
from db.models.refresh_session import RefreshSession
from db.models.user import User
from sqlalchemy import MetaData, pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# CORREÇÃO 1: Unused Imports
# Mantemos isso para garantir que os modelos sejam registrados no SQLAlchemy
_ = [User, RefreshSession, InstructorProfile, InstructorDocument]

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# --- CORREÇÃO 2: Type 'Any' (Solução Definitiva) ---
# Usamos 'cast' para dizer ao linter:
# "Eu sei que Base.metadata parece Any, mas trate-o estritamente como MetaData daqui para frente."
target_metadata = cast(MetaData, Base.metadata)


def run_migrations_offline():
    context.configure(
        url=settings.DATABASE_URL.replace("+asyncpg", ""),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection):
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = settings.DATABASE_URL

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
