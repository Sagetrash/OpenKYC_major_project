# noqa: EXE002
import logging
from typing import Any

import numpy as np
from fastapi.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from backend.core.config import settings
from backend.db.database import get_db
from backend.models.call import (
    CallAnswerResponse,
    CallCompleteRequest,
    CallCompleteResponse,
    CallQuestion,
    CallStartRequest,
    CallStartResponse,
)
from backend.services.call_service import build_call, grade_answer
from backend.services.session_service import get_open_session, log_event
from backend.services.stt_service import transcribe_wav_bytes
from backend.services.voice_service import similarity_to_embedding

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/call", tags=["call"])


@router.post("/start", response_model=CallStartResponse, summary="Start the AI verification call")
def start_call(req: CallStartRequest, db: Session = Depends(get_db)) -> CallStartResponse:
    session = get_open_session(db, req.session_id)
    if not session.transient_identity:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Document step not completed")
    greeting, questions = build_call(session.transient_identity)
    if not questions:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Not enough document data to build questions")
    session.transient_call_state = {
        "greeting": greeting,
        "questions": [{k: q[k] for k in ("id", "text", "kind", "expected")} for q in questions],
        "answers": {},
    }
    log_event(db, session, "call_started", {"question_count": len(questions)})
    db.commit()
    return CallStartResponse(
        greeting=greeting, questions=[CallQuestion(id=q["id"], text=q["text"]) for q in questions]
    )


@router.post("/answer", response_model=CallAnswerResponse, summary="Submit a spoken answer")
async def answer_question(
    session_id: str = Form(...),
    question_id: str = Form(...),
    transcript: str = Form(""),  # browser live caption (fallback only)
    typed_answer: str = Form(""),  # explicit typed answer (takes priority)
    audio: UploadFile | None = File(None),
    db: Session = Depends(get_db),
) -> CallAnswerResponse:
    session = get_open_session(db, session_id)
    state: dict[str, Any] | None = session.transient_call_state
    if not state or "questions" not in state:
        raise HTTPException(status.HTTP_409_CONFLICT, "Call not started")
    q = next((x for x in state["questions"] if x["id"] == question_id), None)
    if q is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown question")

    data = await audio.read() if audio is not None else b""

    # Transcript priority: typed answer > server Whisper transcript of the recording (primary)
    # > browser live caption (only when Whisper is disabled or produced nothing).
    heard, source = typed_answer.strip(), "typed"
    if not heard and data:
        heard, source = (await run_in_threadpool(transcribe_wav_bytes, data) or "").strip(), "server"
    if not heard:
        heard, source = transcript.strip(), "browser"
    if not heard:
        source = None
    correct = bool(heard) and grade_answer(q["kind"], q["text"], q["expected"], heard)

    similarity: float | None = None
    if data and session.transient_voice_embedding:
        try:
            if data:
                sim, err = similarity_to_embedding(data, np.asarray(session.transient_voice_embedding))
                if sim is not None:
                    similarity = round(float(sim), 4)
                else:
                    logger.info("Call answer voice check skipped: %s", err)
        except Exception as e:
            logger.warning("Call answer voice check failed: %s", type(e).__name__)
    voice_match = (similarity >= settings.VOICE_REC_THRESHOLD) if similarity is not None else None

    answers = dict(state.get("answers", {}))
    answers[question_id] = {"correct": correct, "voice_similarity": similarity, "voice_match": voice_match}
    session.transient_call_state = {**state, "answers": answers}
    flag_modified(session, "transient_call_state")
    log_event(db, session, "call_answer",
              {"question_id": question_id, "correct": correct, "voice_similarity": similarity})
    db.commit()
    return CallAnswerResponse(
        question_id=question_id, correct=correct, voice_similarity=similarity,
        voice_match=voice_match, feedback="Answer recorded",
        heard=heard or None, transcript_source=source,
    )


@router.post("/complete", response_model=CallCompleteResponse, summary="Finish the call and score it")
def complete_call(req: CallCompleteRequest, db: Session = Depends(get_db)) -> CallCompleteResponse:
    session = get_open_session(db, req.session_id)
    state: dict[str, Any] | None = session.transient_call_state
    if not state or "questions" not in state:
        raise HTTPException(status.HTTP_409_CONFLICT, "Call not started")
    answers: dict[str, Any] = state.get("answers", {})
    results = []
    for q in state["questions"]:
        a = answers.get(q["id"])
        results.append({
            "id": q["id"], "text": q["text"], "kind": q["kind"],
            "correct": bool(a and a["correct"]),
            "voice_similarity": a.get("voice_similarity") if a else None,
        })
    total = len(results)
    correct = sum(1 for r in results if r["correct"])
    sims = [r["voice_similarity"] for r in results if r["voice_similarity"] is not None]
    score = round(100.0 * correct / total, 2) if total else 0.0
    mean_sim = round(sum(sims) / len(sims), 4) if sims else None
    summary = {"total": total, "answered": len(answers), "correct": correct, "questions": results}
    session.call_score = score
    session.call_voice_similarity = mean_sim
    session.call_summary = summary
    log_event(db, session, "call_completed",
              {"score": score, "correct": correct, "total": total, "voice_similarity": mean_sim})
    db.commit()
    return CallCompleteResponse(**summary, call_score=score, call_voice_similarity=mean_sim)
