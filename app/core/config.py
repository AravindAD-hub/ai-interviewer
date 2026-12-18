import os
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    beyond_presence_api_key: str = os.getenv("BEYOND_PRESENCE_API_KEY", "")
    beyond_presence_api_url: str = os.getenv("BEYOND_PRESENCE_API_URL", "")
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'ai_interviewer.db'}")
    max_resume_size_mb: int = int(os.getenv("MAX_RESUME_SIZE_MB", "5"))
    session_retention_days: int = int(os.getenv("SESSION_RETENTION_DAYS", "30"))


settings = Settings()

