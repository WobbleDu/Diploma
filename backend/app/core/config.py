from pydantic import computed_field  # pyright: ignore[reportMissingImports]
from pydantic_core import MultiHostUrl  # pyright: ignore[reportMissingImports]
from pydantic_settings import BaseSettings, SettingsConfigDict  # pyright: ignore[reportMissingImports]

class Settings(BaseSettings):
    # Современная настройка Pydantic v2 для чтения .env
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True, 
        extra="ignore",
        case_sensitive=True
    )

    PROJECT_NAME: str
    API_V1_STR: str

    # Параметры подключения к БД
    POSTGRES_SERVER: str
    POSTGRES_PORT: int
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str

    # Автоматическая сборка строки подключения
    @computed_field
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str: # Изменили PostgresDsn на str, чтобы asyncpg не ругался
        return str(
            MultiHostUrl.build(
                scheme="postgresql+asyncpg",
                username=self.POSTGRES_USER,
                password=self.POSTGRES_PASSWORD,
                host=self.POSTGRES_SERVER,
                port=self.POSTGRES_PORT,
                path=self.POSTGRES_DB,
            )
        )

    # Параметры безопасности
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
 
    # Настройки Yandex Cloud
    YANDEX_API_KEY: str  
    YANDEX_FOLDER_ID: str  

settings = Settings()