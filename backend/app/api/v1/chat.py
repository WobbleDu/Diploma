from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from pydantic import BaseModel

from app.database.session import get_db
from app.models.chat import ChatSession, Message, ChatStatus, SenderType
from app.schemas.chat import ChatSessionCreate, ChatSessionOut, MessageCreate, MessageOut
from app.services.knowledge import KnowledgeService
from app.services.security import SecurityService

router = APIRouter(prefix="/chat", tags=["Chat & AI Assistant"])

# Схема для валидации входящего запроса
class ChatStatusUpdate(BaseModel):
    status: ChatStatus

    class Config:
        use_enum_values = True  # Позволяет Pydantic работать со значениями строк напрямую

@router.post("/session", response_model=ChatSessionOut, status_code=201)
async def create_chat_session(
    payload: ChatSessionCreate, 
    db: AsyncSession = Depends(get_db)
):
    """
    Создание новой сессии обращения в чат.
    Связывает чат с конкретным клиентом по его client_id.
    """
    new_session = ChatSession(
        client_id=payload.client_id,
        status=ChatStatus.BOT_ACTIVE  # По умолчанию чат начинает обрабатывать ИИ-бот
    )
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    return new_session


from app.services.security import SecurityService  # Не забудьте импортировать сервис

@router.post("/session/{session_id}/message", response_model=MessageOut)
async def send_message(
    session_id: str,
    payload: MessageCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Универсальный эндпоинт отправки сообщений в чат.
    Поддерживает отправку сообщений как Клиентом, так и Оператором.
    """
    # 1. Проверяем, существует ли сессия чата
    session_result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    chat_session = session_result.scalar_one_or_none()
    
    if not chat_session:
        raise HTTPException(status_code=404, detail="Сессия чата не найдена")

    # 2. СЦЕНАРИЙ А: Сообщение отправляет ОПЕРАТОР
    if payload.sender_type == SenderType.OPERATOR:
        # Сообщения оператора маскировать не нужно (он сотрудник банка)
        operator_message = Message(
            session_id=session_id,
            sender_type=SenderType.OPERATOR,
            text=payload.text,
            is_masked=False
        )
        db.add(operator_message)
        await db.commit()
        await db.refresh(operator_message)
        return operator_message  # Просто возвращаем сообщение оператора, ИИ не вызывается

    # 3. СЦЕНАРИЙ Б: Сообщение отправляет КЛИЕНТ (Ваша старая логика)
    # 3.1. Маскируем данные клиента
    clean_text, was_masked = SecurityService.mask_text(payload.text)
        
    client_message = Message(
        session_id=session_id,
        sender_type=SenderType.CLIENT,
        text=clean_text,             
        is_masked=was_masked        
    )
    db.add(client_message)
    await db.flush() 
    
    # 3.2. Логика ответа ИИ или ожидания оператора
    if chat_session.status == ChatStatus.BOT_ACTIVE:
        bot_reply_text = await KnowledgeService.generate_gpt_answer(
            db=db, 
            user_question=clean_text
        )
        
        bot_message = Message(
            session_id=session_id,
            sender_type=SenderType.BOT,
            text=bot_reply_text,
            is_masked=False
        )
        db.add(bot_message)
        await db.commit()
        await db.refresh(bot_message)
        return bot_message # Для клиента возвращаем ответ БОТА (чтобы фронтенд сразу его вывел)
        
    else:
        # Если статус operator_active, бот пишет системную заглушку, 
        # сообщая клиенту, что его запрос передан человеку.
        bot_reply_text = "В данный момент чат переведен на оператора. Пожалуйста, ожидайте ответа человека."
        bot_message = Message(
            session_id=session_id,
            sender_type=SenderType.BOT,
            text=bot_reply_text,
            is_masked=False
        )
        db.add(bot_message)
        await db.commit()
        return client_message # Возвращаем сообщение клиента

@router.patch("/session/{session_id}/status", response_model=dict)
async def update_session_status(
    session_id: str,
    payload: ChatStatusUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Изменение статуса сессии чата (конечный автомат).
    
    Позволяет динамически переключать режимы обработки запросов:
    - Из 'bot_active' в 'operator_active' (клиент позвал оператора, включается суфлёр)
    - Из любого статуса в 'closed' (завершение диалога)
    """
    # 1. Поиск сессии в БД
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    chat_session = result.scalar_one_or_none()
    
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Сессия чата не найдена"
        )
        
    # 2. Обновляем статус на новый из payload
    chat_session.status = payload.status
    
    # 3. Сохраняем изменения в PostgreSQL
    await db.commit()
    
    # 4. Возвращаем отчет для фронтенда
    return {
        "session_id": session_id,
        "new_status": chat_session.status,
        "detail": f"Статус сессии успешно изменен на '{chat_session.status}'"
    }

@router.get("/session/{session_id}/messages", response_model=List[MessageOut])
async def get_session_messages(session_id: str, db: AsyncSession = Depends(get_db)):
    """
    Получение всех сообщений конкретной сессии чата, отсортированных по времени создания.
    """
    # Делаем запрос в базу данных
    query = (
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at.asc()) # Сортируем от старых к новым
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    
    # Если сообщений нет, можно вернуть пустой список (это нормально для нового чата)
    return messages