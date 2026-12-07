# noqa: EXE002
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.api.deps import require_admin
from backend.db.database import get_db
from backend.db.models import SessionStatus, VerificationSession
from backend.models.session import (
    SessionCreatedResponse,
    SessionDetail,
    SessionStats,
    SessionSummary,
)
from backend.services.decision_service import evaluate
from backend.services.session_service import create_session, get_session, log_event, mark_finalized, wipe_transient_pii

router = APIRouter(prefix="/sessions", tags=["sessions"])


class AdminSessionSummary(SessionSummary):
    face_similarity: float | None = None
    voice_similarity: float | None = None


class AdminSessionList(BaseModel):
    items: list[AdminSessionSummary]
    total: int
    limit: int
    offset: int


class DailyDecisions(BaseModel):
    date: str
    approved: int
    manual_review: int
    rejected: int


class AverageComponentScores(BaseModel):
    face_similarity: float | None
    voice_similarity: float | None
    call_score: float | None
    document_confidence: float | None


class AdminSessionStats(SessionStats):
    decisions_last_7_days: list[DailyDecisions]
    average_component_scores: AverageComponentScores


def _avg(values: list[float | None], digits: int = 3) -> float | None:
    vals = [v for v in values if v is not None]
    return round(sum(vals) / len(vals), digits) if vals else None


@router.post("", response_model=SessionCreatedResponse, status_code=status.HTTP_201_CREATED,
             summary="Start a new verification session")
def start_session(db: Session = Depends(get_db)) -> SessionCreatedResponse:
    s = create_session(db)
    return SessionCreatedResponse(session_id=s.id)


@router.get("", response_model=AdminSessionList, summary="List sessions (newest first; admin)",
            dependencies=[Depends(require_admin)])
def list_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status_filter: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> AdminSessionList:
    q = select(VerificationSession)
    count_q = select(func.count()).select_from(VerificationSession)
    if status_filter:
        q = q.where(VerificationSession.status == status_filter)
        count_q = count_q.where(VerificationSession.status == status_filter)
    rows = db.scalars(q.order_by(VerificationSession.created_at.desc(), VerificationSession.id).limit(limit).offset(offset)).all()
    return AdminSessionList(
        items=[AdminSessionSummary.model_validate(r) for r in rows],
        total=db.scalar(count_q) or 0,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=AdminSessionStats, summary="Aggregate stats for the admin dashboard",
            dependencies=[Depends(require_admin)])
def session_stats(db: Session = Depends(get_db)) -> AdminSessionStats:
    counts = dict(db.execute(select(VerificationSession.status, func.count()).group_by(VerificationSession.status)).all())
    by_status = {k: counts.get(k, 0) for k in (
        SessionStatus.IN_PROGRESS, SessionStatus.APPROVED, SessionStatus.MANUAL_REVIEW, SessionStatus.REJECTED)}
    avg = db.scalar(select(func.avg(VerificationSession.final_score)).where(VerificationSession.final_score.is_not(None)))

    today = datetime.now(UTC).date()
    days = [today - timedelta(days=n) for n in range(6, -1, -1)]
    daily = {d.isoformat(): {"approved": 0, "manual_review": 0, "rejected": 0} for d in days}
    finalized = db.execute(
        select(
            VerificationSession.finalized_at,
            VerificationSession.decision,
            VerificationSession.face_similarity,
            VerificationSession.voice_similarity,
            VerificationSession.call_score,
            VerificationSession.document_confidence,
        ).where(VerificationSession.finalized_at.is_not(None))
    ).all()
    for fin_at, decision, *_ in finalized:
        bucket = daily.get(fin_at.date().isoformat())
        if bucket is not None and decision in bucket:
            bucket[decision] += 1

    return AdminSessionStats(
        total=sum(counts.values()),
        by_status=by_status,
        average_final_score=round(avg, 2) if avg is not None else None,
        decisions_last_7_days=[DailyDecisions(date=k, **v) for k, v in daily.items()],
        average_component_scores=AverageComponentScores(
            face_similarity=_avg([r[2] for r in finalized]),
            voice_similarity=_avg([r[3] for r in finalized]),
            call_score=_avg([r[4] for r in finalized], 1),
            document_confidence=_avg([r[5] for r in finalized]),
        ),
    )


@router.post("/{session_id}/finalize", response_model=SessionDetail,
             summary="Run the decision engine, persist the result and erase transient PII (idempotent)")
def finalize_session(session_id: str, db: Session = Depends(get_db)) -> SessionDetail:
    s = get_session(db, session_id)
    if s.status == SessionStatus.IN_PROGRESS:
        result = evaluate(s)
        s.final_score = result.final_score
        s.decision = result.decision
        s.decision_reasons = result.reasons
        s.score_breakdown = result.breakdown
        s.status = result.decision
        wipe_transient_pii(s)
        mark_finalized(s)
        log_event(db, s, "session_finalized", {"decision": result.decision, "final_score": result.final_score})
        db.commit()
        db.refresh(s)
    return SessionDetail.model_validate(s)


@router.get("/{session_id}", response_model=SessionDetail, summary="Get session scores, decision and audit trail")
def read_session(session_id: str, db: Session = Depends(get_db)) -> SessionDetail:
    return SessionDetail.model_validate(get_session(db, session_id))
