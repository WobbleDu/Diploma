from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from app.models.user import UserRole
from uuid import UUID

# Общие поля для пользователя
class UserBase(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.CLIENT

    class Config:
        from_attributes = True  # Позволяет Pydantic читать данные прямо из моделей SQLAlchemy

# Схема для входящего запроса на регистрацию/вход
class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Пароль должен быть не менее 6 символов")

# Схема для ответа клиенту (без хэша пароля!)
class UserOut(UserBase):
    id: UUID
    created_at: datetime

# Схема для выдачи JWT-токена
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    active_session_id: str

class TokenData(BaseModel):
    email: str | None = None
    role: str | None = None