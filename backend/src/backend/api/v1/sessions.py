# noqa: EXE002
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.models.session import SessionCreatedResponse, SessionDetail
from backend.services.session_service import create_session, get_session

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreatedResponse, status_code=status.HTTP_201_CREATED,
             summary="Start a new verification session")
def start_session(db: Session = Depends(get_db)) -> SessionCreatedResponse:
    s = create_session(db)
    return SessionCreatedResponse(session_id=s.id)


@router.get("/{session_id}", response_model=SessionDetail, summary="Get session scores, decision and audit trail")
def read_session(session_id: str, db: Session = Depends(get_db)) -> SessionDetail:
    return SessionDetail.model_validate(get_session(db, session_id))
