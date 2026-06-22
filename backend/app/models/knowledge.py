from sqlalchemy import String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from app.database.base import Base

class BankKnowledgeBase(Base):
    __tablename__ = "bank_knowledge_base"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_name: Mapped[str] = mapped_column(String(255), nullable=False)
    text_chunk: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Объявляем векторную колонку на 2048 измерений
    embedding: Mapped[Vector] = mapped_column(Vector(256), nullable=False)
    
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())