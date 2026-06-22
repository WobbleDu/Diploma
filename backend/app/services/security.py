import re

class SecurityService:
    # 1. Регулярное выражение для банковских карт (16 цифр, могут быть разделены пробелами или дефисами)
    CARD_PATTERN = re.compile(r'\b(?:\d[ -]*?){16}\b')
    
    # 2. Регулярное выражение для телефонов (начинаются с +7, 7, 8; учитывают скобки и дефисы)
    PHONE_PATTERN = re.compile(r'\b(?:\+?7|8)[- _]*?\(?\d{3}\)?[- _]*?\d{3}[- _]*?\d{2}[- _]*?\d{2}\b')
    
    # 3. Регулярное выражение для паспорта РФ (Серия: 4 цифры, Номер: 6 цифр, разделены пробелом или дефисом)
    PASSPORT_PATTERN = re.compile(r'\b\d{4}[- ]*?\d{6}\b')

    @classmethod
    def mask_text(cls, text: str) -> tuple[str, bool]:
        """
        Проверяет текст на наличие персональных данных.
        Возвращает кортеж: (замаскированный_текст, флаг_было_ли_маскирование)
        """
        if not text:
            return text, False
            
        original_text = text
        is_masked = False

        # Маскируем номера карт -> [MASKED_CARD]
        if cls.CARD_PATTERN.search(text):
            text = cls.CARD_PATTERN.sub("[MASKED_CARD]", text)
            is_masked = True

        # Маскируем телефоны -> [MASKED_PHONE]
        if cls.PHONE_PATTERN.search(text):
            text = cls.PHONE_PATTERN.sub("[MASKED_PHONE]", text)
            is_masked = True

        # Маскируем паспорта -> [MASKED_PASSPORT]
        if cls.PASSPORT_PATTERN.search(text):
            text = cls.PASSPORT_PATTERN.sub("[MASKED_PASSPORT]", text)
            is_masked = True

        return text, is_masked