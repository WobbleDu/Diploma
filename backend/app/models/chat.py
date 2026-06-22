import enum
from sqlalchemy import String, Enum, DateTime, ForeignKey, Boolean, Text, func, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base

class ChatStatus(str, enum.Enum):
    BOT_ACTIVE = "bot_active"
    OPERATOR_ACTIVE = "operator_active"
    CLOSED = "closed"

class SenderType(str, enum.Enum):
    CLIENT = "client"
    BOT = "bot"
    OPERATOR = "operator"

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid())
    client_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    operator_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[ChatStatus] = mapped_column(Enum(ChatStatus, name="chat_status_enum"), default=ChatStatus.BOT_ACTIVE, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    client = relationship("User", foreign_keys=[client_id], back_populates="chat_sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.gen_random_uuid())
    session_id: Mapped[str] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    sender_type: Mapped[SenderType] = mapped_column(Enum(SenderType, name="sender_type_enum"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_masked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session = relationship("ChatSession", back_populates="messages")