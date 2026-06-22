from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# Импорты вашей архитектуры проекта
from app.database.session import get_db  # Измените путь к get_db, если он отличается
from app.models.chat import ChatSession, Message, SenderType  # Ваша модель сообщений и ENUM
from app.services.knowledge import KnowledgeService

# Создаем изолированный роутер для операторской панели
router = APIRouter(
    prefix="/operator",
    tags=["Operator Workspace"]
)

@router.get("/session/{session_id}/hint", response_model=dict)
async def get_operator_hint(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Получение интеллектуальной ИИ-подсказки для оператора (Co-pilot).
    
    Берет последнее сообщение, отправленное клиентом в текущей сессии,
    выполняет семантический поиск по векторной базе знаний pgvector и
    генерирует структурированный ответ через YandexGPT.
    
    Данный эндпоинт НЕ сохраняет сгенерированный ответ в историю чата клиента.
    """
    
    # 1. Проверяем существование сессии чата
    session_result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    chat_session = session_result.scalar_one_or_none()
    
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Сессия чата не найдена"
        )
        
    # 2. Получаем самое последнее сообщение, отправленное именно КЛИЕНТОМ
    last_message_result = await db.execute(
        select(Message)
        .where(
            Message.session_id == session_id, 
            Message.sender_type == SenderType.CLIENT
        )
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    last_user_message = last_message_result.scalar_one_or_none()
    
    # Если клиент еще ничего не написал, подсказку генерировать не к чему
    if not last_user_message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="В этой сессии еще нет сообщений от пользователя"
        )
        
    try:
        # 3. Запуск RAG-пайплайна (Поиск векторов 256 -> Промпт -> YandexGPT)
        # Текст сообщения в базе уже замаскирован (PII Masking), утечка данных исключена.
        hint_text = await KnowledgeService.generate_gpt_answer(
            db=db, 
            user_question=last_user_message.text
        )
    except Exception as e:
        # Отрезаем возможные внутренние ошибки серверов Яндекса, чтобы не падал фронтенд
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ошибка генерации подсказки через LLM: {str(e)}"
        )
        
    # 4. Возвращаем JSON-структуру на фронтенд оператора (React)
    return {
        "session_id": session_id,
        "client_message_id": last_user_message.id,
        "client_original_text": last_user_message.text,
        "suggested_hint": hint_text
    }