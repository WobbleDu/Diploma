from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta

from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut, Token
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.config import settings
from app.models.chat import ChatSession
import uuid

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    # Проверяем, существует ли уже пользователь с таким email
    result = await db.execute(select(User).where(User.email == user_in.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже зарегистрирован"
        )
    
    # Хэшируем пароль и сохраняем пользователя
    hashed_password = get_password_hash(user_in.password)
    new_user = User(
        email=user_in.email,
        password_hash=hashed_password,
        role=user_in.role
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@router.post("/login", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: AsyncSession = Depends(get_db)
):
    # 1. Ищем пользователя в БД
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 2. Ищем его активную сессию чата или создаем новую
    # (Предполагаем, что в chat_sessions есть колонка client_id, привязанная к user.id или user.email)
    session_result = await db.execute(
        select(ChatSession)
        .where(ChatSession.client_id == str(user.id)) # или user.email, смотря как у вас в БД
        .where(ChatSession.status != "closed")
        .order_by(ChatSession.created_at.desc())
    )
    active_session = session_result.scalar_one_or_none()
    
    if not active_session:
        # Если активной сессии нет — генерируем её на лету
        active_session = ChatSession(
            id=str(uuid.uuid4()),
            client_id=str(user.id),
            status="bot_active"
        )
        db.add(active_session)
        await db.commit()
        await db.refresh(active_session)

    # 3. Генерируем JWT токен
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role.value}, 
        expires_delta=access_token_expires
    )
    
    # Возвращаем расширенный ответ
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "active_session_id": active_session.id # Фронтенд подхватит этот ID
    }