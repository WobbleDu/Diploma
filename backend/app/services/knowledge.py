import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.knowledge import BankKnowledgeBase
from app.core.config import settings

class KnowledgeService:
    @staticmethod
    async def generate_embedding(text: str, is_query: bool = True) -> list[float]:
        """
        Генерация реального эмбеддинга через Yandex Cloud API.
        Размерность вектора на выходе: 256.
        """
        # Выбираем тип модели в зависимости от того, поисковый запрос это или документ для базы
        model_type = "text-search-query" if is_query else "text-search-doc"
        
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding"
        headers = {
            "Authorization": f"Api-Key {settings.YANDEX_API_KEY}",
            "x-folder-id": settings.YANDEX_FOLDER_ID
        }
        payload = {
            "modelUri": f"emb://{settings.YANDEX_FOLDER_ID}/{model_type}/latest",
            "text": text
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers, timeout=10.0)
                if response.status_code != 200:
                    # Если ключ пустой или ошибка Яндекса — временно возвращаем нули, чтобы код не падал
                    print(f"Ошибка Yandex API ({response.status_code}): {response.text}")
                    return [0.0] * 256
                
                data = response.json()
                return data["embedding"]
            except Exception as e:
                print(f"Исключение при запросе эмбеддинга: {str(e)}")
                return [0.0] * 256

    @classmethod
    async def add_knowledge_chunk(
        cls, db: AsyncSession, doc_name: str, text_chunk: str
    ) -> BankKnowledgeBase:
        # Указываем is_query=False, так как это документ
        embedding = await cls.generate_embedding(text_chunk, is_query=False)
        
        db_chunk = BankKnowledgeBase(
            document_name=doc_name,
            text_chunk=text_chunk,
            embedding=embedding
        )
        db.add(db_chunk)
        await db.commit()
        await db.refresh(db_chunk)
        return db_chunk

    @classmethod
    async def search_similar_chunks(
        cls, db: AsyncSession, query_text: str, limit: int = 3
    ) -> list[BankKnowledgeBase]:
        # Указываем is_query=True, так как это поисковый запрос пользователя
        query_embedding = await cls.generate_embedding(query_text, is_query=True)
        
        stmt = (
            select(BankKnowledgeBase)
            .order_by(BankKnowledgeBase.embedding.l2_distance(query_embedding))
            .limit(limit)
        )
        
        result = await db.execute(stmt)
        return list(result.scalars().all())
    
    @classmethod
    async def generate_gpt_answer(cls, db: AsyncSession, user_question: str) -> str:
        """
        Полноценный RAG-пайплайн:
        1. Ищет релевантные куски документов в БД.
        2. Формирует контекст для модели.
        3. Запрашивает текстовый ответ у YandexGPT.
        """
        # 1. Поиск похожих кусков текста в нашей базе знаний
        similar_chunks = await cls.search_similar_chunks(db, query_text=user_question, limit=2)
        
        # 2. Собираем найденный контекст в единую строку
        if similar_chunks:
            context_text = "\n\n".join([chunk.text_chunk for chunk in similar_chunks])
        else:
            context_text = "Информации о правилах банка в базе данных не найдено."

        # 3. Настройка запроса к YandexGPT (используем модель yandexgpt-lite для скорости)
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        headers = {
            "Authorization": f"Api-Key {settings.YANDEX_API_KEY}",
            "x-folder-id": settings.YANDEX_FOLDER_ID
        }
        
        payload = {
            "modelUri": f"gpt://{settings.YANDEX_FOLDER_ID}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.3, # Низкая температура для строгости ответов
                "maxTokens": 1000
            },
            "messages": [
                {
                    "role": "system",
                    "text": (
                        "Ты — ведущий финансовый консультант АО 'Сигма-Банк'. "
                        "Твоя задача — развернуто, вежливо и профессионально отвечать на вопросы клиентов, "
                        "используя предоставленный контекст из базы знаний.\n"
                        "ПРАВИЛА ОТВЕТА:\n"
                        "1. Обязательно поприветствуй клиента и прояви заботу.\n"
                        "2. Не выдумывай цифры из воздуха и проводи расчёты только если этого просит пользователь.\n"
                        "3. Пиши структурировано, используй списки и абзацы для удобства чтения.\n"
                        "4. В конце ответа предложи помочь с оформлением или ответить на дополнительные вопросы.\n"
                        "5. Не придумывай условия от себя, опирайся только на цифры из контекста.\n\n"
                        f"КОНТЕКСТ ИЗ БАЗЫ ЗНАНИЙ:\n{context_text}"
                    )
                },
                {
                    "role": "user",
                    "text": user_question
                }
            ]
        }

        # 4. Отправляем запрос в Яндекс
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers, timeout=15.0)
                if response.status_code != 200:
                    print(f"Ошибка Yandex GPT API ({response.status_code}): {response.text}")
                    return "Извините, возникла техническая ошибка при генерации ответа. Попробуйте позже."
                
                data = response.json()
                # Вытаскиваем текст ответа из структуры Яндекса
                return data["result"]["alternatives"][0]["message"]["text"]
                
            except Exception as e:
                print(f"Исключение при генерации ответа GPT: {str(e)}")
                return "Не удалось связаться с сервером генерации текста."
        