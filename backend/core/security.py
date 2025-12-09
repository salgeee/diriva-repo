# back-end/core/security.py
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
ALGORITHM = settings.JWT_ALGORITHM


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(subject: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    # CORREÇÃO: Definimos que os valores só podem ser strings OU inteiros
    to_encode: dict[str, str | int] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }

    return jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def create_refresh_token(subject: str) -> str:
    # Refresh tokens duram mais e não carregam role, servem apenas para renovar
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    # CORREÇÃO AQUI: Adicionamos 'jti' (JWT ID) para garantir que o token seja sempre único
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
        "jti": str(uuid.uuid4()),  # <--- Isso torna o hash único mesmo no mesmo segundo
    }

    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def hash_token(token: str) -> str:
    """
    Gera um hash SHA-256 do token de refresh para salvar no banco.
    Isso impede que, se o banco vazar, o atacante consiga usar os tokens.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def hash_cpf(cpf_digits: str) -> str:
    """
    Gera o hash do CPF usando o PEPPER definido no .env.
    Isso é crucial para anonimização (LGPD).
    """
    # Combina o CPF com o Segredo antes de criar o hash
    text_to_hash = f"{cpf_digits}{settings.CPF_PEPPER}"
    return hashlib.sha256(text_to_hash.encode()).hexdigest()
