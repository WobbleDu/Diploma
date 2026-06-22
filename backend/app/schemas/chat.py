from pydantic import BaseModel
from datetime import datetime
from app.models.chat import ChatStatus, SenderType

class MessageCreate(BaseModel):
    text: str
    # Опциональное поле со значением SenderType.CLIENT по умолчанию
    sender_type: SenderType = SenderType.CLIENT 

class MessageOut(BaseModel):
    id: str
    session_id: str
    sender_type: SenderType
    text: str
    is_masked: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionCreate(BaseModel):
    client_id: str
    pass

class ChatSessionOut(BaseModel):
    id: str
    client_id: str
    operator_id: str | None
    status: ChatStatus
    created_at: datetime

    class Config:
        from_attributes = True