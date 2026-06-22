from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.config import settings
import app.models

from app.database.session import get_db  # Наша зависимость подключения
from app.api.v1.auth import router as auth_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.chat import router as chat_router
from app.api.v1.operator import router as operator_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(knowledge_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(operator_router, prefix=settings.API_V1_STR)

@app.get("/")
async def root():
    return {"status": "ok", "message": "Bank LLM Assistant Backend is running"}

# НОВЫЙ ТЕСТОВЫЙ ЭНДПОИНТ ДЛЯ ПРОВЕРКИ СВЯЗИ С Docker-БД
@app.get("/test-db")
async def test_db_connection(db: AsyncSession = Depends(get_db)):
    try:
        # Выполняем простейший сырой SQL-запрос для проверки асинхронного соединения
        result = await db.execute(text("SELECT 1"))
        val = result.scalar()
        
        # Проверяем, видит ли база данных наше расширение векторного поиска
        vector_check = await db.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector';"))
        vector_exists = vector_check.scalar() is not None
        
        return {
            "status": "success",
            "database_connected": val == 1,
            "pgvector_extension_active": vector_exists,
            "message": "Бэкенд успешно связался с PostgreSQL в Docker!"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка подключения к БД: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)