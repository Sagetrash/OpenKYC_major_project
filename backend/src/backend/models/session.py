# noqa: EXE002
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class SessionCreatedResponse(BaseModel):
    session_id: str


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    event_type: str
    detail: dict[str, Any] | None


class SessionDetail(BaseModel):
    """Public view of a session. Never includes transient PII columns."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
    status: str
    document_type: str | None
    issuing_country: str | None
    document_confidence: float | None
    document_fields_found: int | None
    document_expired: bool | None
    portrait_found: bool | None
    face_similarity: float | None
    face_match: bool | None
    liveness_score: float | None
    liveness_passed: bool | None
    voice_similarity: float | None
    voice_match: bool | None
    call_score: float | None
    call_voice_similarity: float | None
    call_summary: dict[str, Any] | None
    final_score: float | None
    decision: str | None
    decision_reasons: list[str] | None
    score_breakdown: dict[str, Any] | None
    finalized_at: datetime | None
    events: list[AuditEventOut] = []


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    status: str
    decision: str | None
    final_score: float | None
    document_type: str | None
    issuing_country: str | None
    face_match: bool | None
    voice_match: bool | None
    call_score: float | None


class SessionList(BaseModel):
    items: list[SessionSummary]
    total: int
    limit: int
    offset: int


class SessionStats(BaseModel):
    total: int
    by_status: dict[str, int]
    average_final_score: float | None
