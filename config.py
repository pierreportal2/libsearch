import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "3306"))
    db_user: str = os.getenv("DB_USER", "books")
    db_password: str = os.getenv("DB_PASSWORD", "books_pass")
    db_name: str = os.getenv("DB_NAME", "books_archive")

    es_host: str = os.getenv("ES_HOST", "localhost")
    es_port: int = int(os.getenv("ES_PORT", "9200"))
    es_index: str = os.getenv("ES_INDEX", "books")

    batch_size: int = int(os.getenv("BATCH_SIZE", "1000"))

    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    app_debug: bool = os.getenv("APP_DEBUG", "false").lower() == "true"
    app_secret_key: str = os.getenv("APP_SECRET_KEY", "change-me")


settings = Settings()
