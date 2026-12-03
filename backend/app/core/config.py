from pydantic_settings import BaseSettings
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent.parent
BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = WORKSPACE_ROOT / "storage"
VIDEO_UPLOAD_DIR = STORAGE_DIR / "videos"
EVIDENCE_DIR = STORAGE_DIR / "evidence"
KEYFRAMES_DIR = EVIDENCE_DIR / "keyframes"
CLIPS_DIR = EVIDENCE_DIR / "clips"

# Ensure storage directories exist
for p in [STORAGE_DIR, VIDEO_UPLOAD_DIR, EVIDENCE_DIR, KEYFRAMES_DIR, CLIPS_DIR]:
    p.mkdir(parents=True, exist_ok=True)

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered Lost Item Tracking System"
    API_V1_STR: str = "/api"
    SECRET_KEY: str = "cctv-lost-item-tracker-secret-key-change-in-prod-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # SQLite Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/tracking_system.db"

    # Default Retention in days
    DATA_RETENTION_DAYS: int = 30

    class Config:
        case_sensitive = True

settings = Settings()
