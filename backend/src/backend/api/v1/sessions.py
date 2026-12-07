# noqa: EXE002
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import SessionStatus, VerificationSession
from backend.models.session import (
    SessionCreatedResponse,
    SessionDetail,
    SessionList,
    SessionStats,
    SessionSummary,
)
from backend.services.decision_service import evaluate
from backend.services.session_service import create_session, get_session, log_event, mark_finalized, wipe_transient_pii

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreatedResponse, status_code=status.HTTP_201_CREATED,
             summary="Start a new verification session")
def start_session(db: Session = Depends(get_db)) -> SessionCreatedResponse:
    s = create_session(db)
    return SessionCreatedResponse(session_id=s.id)


@router.get("", response_model=SessionList, summary="List sessions (newest first)")
def list_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status_filter: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> SessionList:
    q = select(VerificationSession)
    count_q = select(func.count()).select_from(VerificationSession)
    if status_filter:
        q = q.where(VerificationSession.status == status_filter)
        count_q = count_q.where(VerificationSession.status == status_filter)
    rows = db.scalars(q.order_by(VerificationSession.created_at.desc(), VerificationSession.id).limit(limit).offset(offset)).all()
    return SessionList(
        items=[SessionSummary.model_validate(r) for r in rows],
        total=db.scalar(count_q) or 0,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=SessionStats, summary="Aggregate counts by status and average score")
def session_stats(db: Session = Depends(get_db)) -> SessionStats:
    counts = dict(db.execute(select(VerificationSession.status, func.count()).group_by(VerificationSession.status)).all())
    by_status = {k: counts.get(k, 0) for k in (
        SessionStatus.IN_PROGRESS, SessionStatus.APPROVED, SessionStatus.MANUAL_REVIEW, SessionStatus.REJECTED)}
    avg = db.scalar(select(func.avg(VerificationSession.final_score)).where(VerificationSession.final_score.is_not(None)))
    return SessionStats(total=sum(counts.values()), by_status=by_status,
                        average_final_score=round(avg, 2) if avg is not None else None)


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
