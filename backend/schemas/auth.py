# back-end/schemas/auth.py
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    cpf: str | None = Field(default=None, max_length=14)
    role: str | None = Field(
        default=None
    )  # opcional: "INSTRUCTOR" no onboarding do instrutor


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    user_id: str
    role: str
