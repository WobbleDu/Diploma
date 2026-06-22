import enum
from sqlalchemy import String, Enum, DateTime, func, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base

class UserRole(str, enum.Enum):
    CLIENT = "client"
    OPERATOR = "operator"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid())
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
    Enum(UserRole, name="user_role_enum", values_callable=lambda x: [e.value for e in x]), 
    default=UserRole.CLIENT, 
    nullable=False
)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Связь с сессиями чатов
    chat_sessions: Mapped[list["ChatSession"]] = relationship(
        "ChatSession", 
        foreign_keys="[ChatSession.client_id]", 
        back_populates="client"
    )