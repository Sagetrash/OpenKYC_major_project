# noqa: EXE002
"""Helpers for reading/writing verification sessions and their audit trail."""
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db.models import AuditEvent, SessionStatus, VerificationSession
from backend.models.document import ExtractedDocumentData

_DOC_FIELDS = ("full_name", "dob", "document_number", "expiry_date", "issuing_country")


def log_event(db: Session, session: VerificationSession, event_type: str, detail: dict[str, Any] | None = None) -> None:
    db.add(AuditEvent(session_id=session.id, event_type=event_type, detail=detail or {}))


def create_session(db: Session) -> VerificationSession:
    s = VerificationSession()
    db.add(s)
    db.flush()
    log_event(db, s, "session_created")
    db.commit()
    return s


def get_session(db: Session, session_id: str) -> VerificationSession:
    s = db.get(VerificationSession, session_id)
    if s is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification session not found")
    return s


def get_open_session(db: Session, session_id: str) -> VerificationSession:
    s = get_session(db, session_id)
    if s.status != SessionStatus.IN_PROGRESS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Verification session already finalized")
    return s


def _parse_ddmmyyyy(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value.strip(), fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def record_document(
    db: Session, session: VerificationSession, data: ExtractedDocumentData, portrait_found: bool
) -> None:
    expiry = _parse_ddmmyyyy(data.expiry_date)
    session.document_type = data.document_type
    session.issuing_country = data.issuing_country
    session.document_confidence = data.confidence_score
    session.document_fields_found = sum(1 for f in _DOC_FIELDS if getattr(data, f))
    session.document_expired = (expiry < datetime.now(UTC)) if expiry else None
    session.portrait_found = portrait_found
    session.transient_identity = {
        "full_name": data.full_name,
        "dob": data.dob,
        "document_number": data.document_number,
        "expiry_date": data.expiry_date,
        "issuing_country": data.issuing_country,
        "document_type": data.document_type,
    }
    log_event(db, session, "document_processed", {
        "document_type": data.document_type,
        "confidence": data.confidence_score,
        "fields_found": session.document_fields_found,
        "expired": session.document_expired,
        "portrait_found": portrait_found,
    })
    db.commit()


def record_face(db: Session, session: VerificationSession, similarity: float, match: bool | None, error: str | None) -> None:
    session.face_similarity = similarity if error is None else None
    session.face_match = match
    log_event(db, session, "face_verified", {"similarity": round(similarity, 4), "match": match, "error": error})
    db.commit()


def record_voice(
    db: Session,
    session: VerificationSession,
    similarity: float,
    match: bool | None,
    error: str | None,
    enrollment_embedding: list[float] | None,
) -> None:
    session.voice_similarity = similarity if error is None else None
    session.voice_match = match
    if enrollment_embedding is not None:
        session.transient_voice_embedding = enrollment_embedding
    log_event(db, session, "voice_verified", {"similarity": round(similarity, 4), "match": match, "error": error})
    db.commit()


def wipe_transient_pii(session: VerificationSession) -> None:
    session.transient_identity = None
    session.transient_voice_embedding = None
    session.transient_call_state = None


def mark_finalized(session: VerificationSession) -> None:
    session.finalized_at = datetime.now(UTC)
