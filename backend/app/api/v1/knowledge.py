from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.database.session import get_db
from app.services.knowledge import KnowledgeService
from app.services.document_processor import DocumentProcessor

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base & RAG"])

# Временные схемы прямо в файле для быстрого контроля
class ChunkCreateSchema(BaseModel):
    document_name: str
    text_chunk: str

class SearchQuerySchema(BaseModel):
    query: str

@router.post("/add", status_code=status.HTTP_201_CREATED)
async def add_chunk(payload: ChunkCreateSchema, db: AsyncSession = Depends(get_db)):
    try:
        chunk = await KnowledgeService.add_knowledge_chunk(
            db=db, 
            doc_name=payload.document_name, 
            text_chunk=payload.text_chunk
        )
        return {"status": "added", "id": chunk.id, "document": chunk.document_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения вектора: {str(e)}")

@router.post("/search")
async def search_knowledge(payload: SearchQuerySchema, db: AsyncSession = Depends(get_db)):
    # Метод возвращает сырые куски текста, которые релевантны запросу пользователя
    results = await KnowledgeService.search_similar_chunks(db=db, query_text=payload.query)
    return [
        {
            "id": item.id,
            "document": item.document_name,
            "text": item.text_chunk
        }
        for item in results
    ]

@router.post("/upload-file")
async def upload_knowledge_file(
    file: UploadFile = File(...),
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    db: AsyncSession = Depends(get_db)
):
    """
    Загрузка документа (.txt или .pdf) в базу знаний.
    Автоматически парсит файл, бьет его на семантические чанки,
    генерирует векторные эмбеддинги через Yandex Cloud и сохраняет в СУБД.
    """
    # 1. Валидация расширения
    if not (file.filename.endswith('.txt') or file.filename.endswith('.pdf')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Допускаются только файлы форматов .txt и .pdf"
        )
        
    try:
        # 2. Читаем байты и извлекаем текст
        file_bytes = await file.read()
        raw_text = DocumentProcessor.extract_text(file_bytes, file.filename)
        
        if not raw_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Файл пуст или не содержит печатного текста"
            )
            
        # 3. Нарезаем текст на куски
        chunks = DocumentProcessor.split_text(raw_text, chunk_size, chunk_overlap)
        
        # 4. Поочередно загоняем чанки в ваш готовый метод RAG-пайплайна
        # Предполагаем, что у вас в KnowledgeService есть метод add_knowledge_chunk
        for chunk in chunks:
            await KnowledgeService.add_knowledge_chunk(
                db=db,
                doc_name=file.filename, # type: ignore
                text_chunk=chunk
            )
            
        return {
            "status": "success",
            "filename": file.filename,
            "chunks_created": len(chunks),
            "detail": f"Документ успешно обработан и разбит на {len(chunks)} векторов."
        }
        
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при обработке файла: {str(e)}"
        )