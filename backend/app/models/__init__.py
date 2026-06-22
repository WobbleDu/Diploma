from app.database.base import Base
from app.models.user import User, UserRole
from app.models.chat import ChatSession, Message, ChatStatus, SenderType
from app.models.knowledge import BankKnowledgeBase

# Экспортируем их для удобства
__all__ = [
    "Base",
    "User",
    "UserRole",
    "ChatSession",
    "Message",
    "ChatStatus",
    "SenderType",
    "BankKnowledgeBase",
]