import io
from pypdf import PdfReader

class DocumentProcessor:
    @staticmethod
    def extract_text(file_bytes: bytes, filename: str) -> str:
        """Извлекает сырой текст из файлов .txt или .pdf"""
        if filename.endswith('.txt'):
            return file_bytes.decode('utf-8', errors='ignore')
            
        elif filename.endswith('.pdf'):
            pdf_file = io.BytesIO(file_bytes)
            reader = PdfReader(pdf_file)
            text = ""
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            return text
            
        else:
            raise ValueError("Неподдерживаемый формат файла. Разрешены только .txt и .pdf")

    @staticmethod
    def split_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
        """Режет текст на чанки с перекрытием (Sliding Window)"""
        if not text:
            return []
            
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Сдвигаем указатель вперед с учетом перекрытия
            start += (chunk_size - chunk_overlap)
            
        return chunks