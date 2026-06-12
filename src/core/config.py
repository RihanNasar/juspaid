"""
Configuration module for the Telegram RAG Bot.
Loads environment variables using Pydantic BaseSettings.
"""

from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base paths (since this is in src/core/config.py, root is 2 levels up)
BASE_DIR = Path(__file__).parent.parent.parent
DOCS_FOLDER = BASE_DIR / "docs"
DATA_FOLDER = BASE_DIR / "data"
CHROMA_DB_PATH = DATA_FOLDER / "chroma_db"
CONVERSATIONS_PATH = BASE_DIR / "conversations"
TEMP_AUDIO_PATH = BASE_DIR / "temp_audio"

# Ensure directories exist
DOCS_FOLDER.mkdir(exist_ok=True)
DATA_FOLDER.mkdir(exist_ok=True)
CHROMA_DB_PATH.mkdir(exist_ok=True)
CONVERSATIONS_PATH.mkdir(exist_ok=True)
TEMP_AUDIO_PATH.mkdir(exist_ok=True)

class Settings(BaseSettings):
    TELEGRAM_BOT_TOKEN: str
    OPENAI_API_KEY: str
    
    DOCS_FOLDER: Path = BASE_DIR / "docs"
    DATA_FOLDER: Path = BASE_DIR / "data"
    CHROMA_DB_PATH: Path = DATA_FOLDER / "chroma_db"
    CONVERSATIONS_PATH: Path = BASE_DIR / "conversations"
    TEMP_AUDIO_PATH: Path = BASE_DIR / "temp_audio"
    
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_WHISPER_MODEL: str = "whisper-1"
    
    WHATSAPP_BUSINESS_ACCOUNT_ID: Optional[str] = None
    WHATSAPP_PHONE_NUMBER_ID: Optional[str] = None
    WHATSAPP_ACCESS_TOKEN: Optional[str] = None
    WHATSAPP_VERIFY_TOKEN: str = "juspaid_verify_token"
    WHATSAPP_WEBHOOK_PORT: int = 5000
    
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K_RESULTS: int = 4
    
    MAX_CONVERSATION_HISTORY: int = 10
    CHROMA_COLLECTION_NAME: str = "telegram_rag_docs"
    
    WEBSITES_TO_SCRAPE: List[str] = ["https://www.juspaidinternational.com/"]

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

settings = Settings()
