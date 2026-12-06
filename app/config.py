# app/config.py — Centralized Enterprise Configuration
import os
from pathlib import Path
from typing import Dict, Any, List
from pydantic import BaseModel, Field

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
RECRUITMENT_DATA_DIR = BASE_DIR / "recruitment_data"
DATABASE_PATH = BASE_DIR / "recruitment.db"

class Settings(BaseModel):
    # App Information
    APP_NAME: str = "SRHU AI Recruitment & Screening Intelligence"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "production")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    # API & Server Settings
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_PREFIX: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "srhu-enterprise-secret-key-change-in-production-2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Database Settings
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DATABASE_PATH.as_posix()}")
    
    # Storage Paths
    BASE_STORAGE_DIR: Path = RECRUITMENT_DATA_DIR
    
    # AI Engine Configuration
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "phi3")
    OLLAMA_TIMEOUT_SECONDS: int = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "45"))
    
    # Screening Thresholds
    SELECTION_SCORE_THRESHOLD: int = int(os.getenv("SELECTION_SCORE_THRESHOLD", "60"))
    MUST_HAVE_MIN_MATCH: int = int(os.getenv("MUST_HAVE_MIN_MATCH", "2"))
    ROLE_DETECTION_THRESHOLD: int = int(os.getenv("ROLE_DETECTION_THRESHOLD", "2"))
    
    # Email / Ingestion Settings
    EMAIL: str = os.getenv("EMAIL", "")
    PASSWORD: str = os.getenv("PASSWORD", "")
    IMAP_SERVER: str = os.getenv("IMAP_SERVER", "imap.gmail.com")
    IMAP_PORT: int = int(os.getenv("IMAP_PORT", "993"))
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    POLL_INTERVAL_SECONDS: int = int(os.getenv("POLL_INTERVAL_SECONDS", "3"))

    # Security
    ALLOWED_ORIGINS: List[str] = ["*"]
    DEFAULT_ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    DEFAULT_ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "Admin@SRHU2026")

settings = Settings()

# Ensure critical directories exist
os.makedirs(settings.BASE_STORAGE_DIR, exist_ok=True)

