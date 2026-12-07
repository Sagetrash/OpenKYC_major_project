# noqa: EXE002
import secrets

from fastapi import Header, HTTPException, status

from backend.core.config import settings


def require_admin(x_admin_key: str | None = Header(None)) -> None:
    """Guard for admin-only endpoints. Open when ADMIN_API_KEY is unset (local dev)."""
    expected = settings.ADMIN_API_KEY
    if not expected:
        return
    if x_admin_key is None or not secrets.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin key required")
