# noqa: EXE002
"""ORM models.

Privacy model
-------------
* Raw images and audio are NEVER persisted.
* Identity fields (name, DOB, document number) and the voice embedding are held
  in ``transient_*`` columns only while the session is in progress, because the
  AI call step needs them to generate/grade questions and re-verify the speaker.
  They are wiped (set to NULL) when the session is finalized.
* What remains permanently is non-identifying: document type/country, scores,
  the decision, its reasons, and an audit trail.
"""
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Dialect, Float, ForeignKey, Integer, String
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.database import Base


def _now() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator[datetime]):
    """Timezone-aware UTC datetimes on every backend.

    SQLite drops tzinfo, so naive values come back and serialise without an
    offset (browsers then read them as local time). Store UTC, return UTC-aware.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class SessionStatus:
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    MANUAL_REVIEW = "manual_review"
    REJECTED = "rejected"


class VerificationSession(Base):
    __tablename__ = "verification_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=_now, onupdate=_now)
    status: Mapped[str] = mapped_column(String(20), default=SessionStatus.IN_PROGRESS, index=True)

    # --- Step 1: document (non-identifying, persisted) ---
    document_type: Mapped[str | None] = mapped_column(String(64))
    issuing_country: Mapped[str | None] = mapped_column(String(64))
    document_confidence: Mapped[float | None] = mapped_column(Float)
    document_fields_found: Mapped[int | None] = mapped_column(Integer)
    document_expired: Mapped[bool | None] = mapped_column(Boolean)
    portrait_found: Mapped[bool | None] = mapped_column(Boolean)

    # --- Step 2: face ---
    face_similarity: Mapped[float | None] = mapped_column(Float)
    face_match: Mapped[bool | None] = mapped_column(Boolean)

    # --- Liveness (Phase 2) ---
    liveness_score: Mapped[float | None] = mapped_column(Float)
    liveness_passed: Mapped[bool | None] = mapped_column(Boolean)

    # --- Step 3: voice ---
    voice_similarity: Mapped[float | None] = mapped_column(Float)
    voice_match: Mapped[bool | None] = mapped_column(Boolean)

    # --- Step 4: AI call ---
    call_score: Mapped[float | None] = mapped_column(Float)  # 0..100
    call_voice_similarity: Mapped[float | None] = mapped_column(Float)
    call_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON)  # questions + correctness, no expected answers

    # --- Step 5: decision ---
    final_score: Mapped[float | None] = mapped_column(Float)  # 0..100
    decision: Mapped[str | None] = mapped_column(String(20))
    decision_reasons: Mapped[list[str] | None] = mapped_column(JSON)
    score_breakdown: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    finalized_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    # --- Transient PII: wiped on finalize ---
    transient_identity: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    transient_voice_embedding: Mapped[list[float] | None] = mapped_column(JSON(none_as_null=True))
    transient_call_state: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))  # questions WITH expected answers

    events: Mapped[list["AuditEvent"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="AuditEvent.id"
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("verification_sessions.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=_now)
    event_type: Mapped[str] = mapped_column(String(48))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    session: Mapped[VerificationSession] = relationship(back_populates="events")
