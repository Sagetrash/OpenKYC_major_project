# noqa: EXE002
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


def _csv_env(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


def _normalize_db_url(url: str) -> str:
    """Managed Postgres providers (Neon, Supabase, Render) hand out postgres:// URLs.
    SQLAlchemy needs the explicit psycopg (v3) driver prefix."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


class Settings(BaseModel):
    PROJECT_NAME: str = "OpenKYC Backend"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # --- Biometric thresholds (raw cosine similarity) ---
    FACE_REC_THRESHOLD: float = float(os.getenv("FACE_REC_THRESHOLD", "0.2"))
    VOICE_REC_THRESHOLD: float = float(os.getenv("VOICE_REC_THRESHOLD", "0.65"))

    # --- Decision policy ---
    # When true, a session without a liveness result cannot be auto-approved.
    # A *failed* liveness check always rejects, regardless of this flag.
    LIVENESS_REQUIRED: bool = os.getenv("LIVENESS_REQUIRED", "false").lower() in ("1", "true", "yes")

    # --- Admin dashboard ---
    # When non-empty, GET /sessions and /sessions/stats require header X-Admin-Key. Empty = open (local dev).
    ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "")

    # --- Gemini ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OCR_MODEL_NAME: str = os.getenv("OCR_MODEL_NAME", "gemini-3.1-flash-lite")
    # Tried in order when the primary model is overloaded/rate-limited (free tier 503/429).
    GEMINI_FALLBACK_MODELS: list[str] = _csv_env("GEMINI_FALLBACK_MODELS", "gemini-2.5-flash,gemini-flash-latest")
    CALL_MODEL_NAME: str = os.getenv("CALL_MODEL_NAME", os.getenv("OCR_MODEL_NAME", "gemini-3.1-flash-lite"))

    # --- Server-side speech-to-text (faster-whisper) for the AI call ---
    STT_ENABLED: bool = os.getenv("STT_ENABLED", "true").lower() in ("1", "true", "yes")
    STT_MODEL_NAME: str = os.getenv("STT_MODEL_NAME", "base.en")  # tiny.en | base.en | small.en

    # --- Persistence ---
    # Local dev: SQLite file. Production: managed Postgres (e.g. Neon) via DATABASE_URL.
    DATABASE_URL: str = _normalize_db_url(os.getenv("DATABASE_URL", "sqlite:///./openkyc.db"))

    # --- Paths ---
    ASSETS_DIR: Path = Path(__file__).parent.parent / "assets"

    # --- CORS (comma-separated in env, e.g. "https://openkyc.vercel.app") ---
    CORS_ORIGINS: list[str] = _csv_env(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    )


settings = Settings()
