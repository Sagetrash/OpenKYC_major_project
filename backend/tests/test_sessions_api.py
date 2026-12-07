import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.v1.sessions import router
from backend.core.config import settings
from backend.db.database import SessionLocal, init_db
from backend.db.models import VerificationSession

init_db()
app = FastAPI()
app.include_router(router, prefix="/api/v1")
client = TestClient(app)


def _new() -> str:
    return client.post("/api/v1/sessions").json()["session_id"]


def _fill(sid: str) -> None:
    with SessionLocal() as db:
        s = db.get(VerificationSession, sid)
        s.document_type = "passport"
        s.issuing_country = "IN"
        s.document_confidence = 0.95
        s.document_fields_found = 5
        s.document_expired = False
        s.portrait_found = True
        s.face_similarity = 0.5
        s.face_match = True
        s.liveness_score = 90
        s.liveness_passed = True
        s.voice_similarity = 0.8
        s.voice_match = True
        s.call_score = 90
        s.transient_identity = {"full_name": "X"}
        s.transient_voice_embedding = [0.1, 0.2]
        s.transient_call_state = {"q": 1}
        db.commit()


def test_finalize_flow_and_idempotency():
    sid = _new()
    _fill(sid)
    r = client.post(f"/api/v1/sessions/{sid}/finalize")
    assert r.status_code == 200
    d = r.json()
    assert d["decision"] == "approved" and d["status"] == "approved"
    assert d["final_score"] >= 75 and d["decision_reasons"] and d["finalized_at"]
    assert "face" in d["score_breakdown"]
    with SessionLocal() as db:
        s = db.get(VerificationSession, sid)
        assert s.transient_identity is None
        assert s.transient_voice_embedding is None
        assert s.transient_call_state is None
    n_events = len(d["events"])
    d2 = client.post(f"/api/v1/sessions/{sid}/finalize").json()
    assert len(d2["events"]) == n_events and d2["final_score"] == d["final_score"]
    assert [e["event_type"] for e in d["events"]].count("session_finalized") == 1


def test_finalize_empty_rejected():
    sid = _new()
    d = client.post(f"/api/v1/sessions/{sid}/finalize").json()
    assert d["decision"] == "rejected"


def test_list_and_stats():
    sid = _new()
    client.post(f"/api/v1/sessions/{sid}/finalize")
    r = client.get("/api/v1/sessions", params={"limit": 2})
    body = r.json()
    assert r.status_code == 200 and len(body["items"]) <= 2 and body["total"] >= 1
    assert "final_score" in body["items"][0]
    rej = client.get("/api/v1/sessions", params={"status": "rejected"}).json()
    assert rej["total"] >= 1 and all(i["status"] == "rejected" for i in rej["items"])
    st = client.get("/api/v1/sessions/stats")
    assert st.status_code == 200
    j = st.json()
    assert j["total"] == sum(j["by_status"].values()) and j["by_status"]["rejected"] >= 1
    assert j["average_final_score"] is not None


def test_404():
    assert client.post("/api/v1/sessions/nope/finalize").status_code == 404
    assert client.get("/api/v1/sessions/nope").status_code == 404


def test_admin_key_required_when_set(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "s3cret")
    for path in ("/api/v1/sessions", "/api/v1/sessions/stats"):
        r = client.get(path)
        assert r.status_code == 401 and r.json() == {"detail": "Admin key required"}
        assert client.get(path, headers={"X-Admin-Key": "wrong"}).status_code == 401
        assert client.get(path, headers={"X-Admin-Key": "s3cret"}).status_code == 200
    # verification flow stays open
    sid = _new()
    assert client.get(f"/api/v1/sessions/{sid}").status_code == 200
    assert client.post(f"/api/v1/sessions/{sid}/finalize").status_code == 200


def test_admin_open_when_key_unset(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "")
    assert client.get("/api/v1/sessions").status_code == 200
    assert client.get("/api/v1/sessions/stats").status_code == 200


def test_stats_extended_fields():
    sid = _new()
    _fill(sid)
    client.post(f"/api/v1/sessions/{sid}/finalize")
    j = client.get("/api/v1/sessions/stats").json()
    days = j["decisions_last_7_days"]
    assert len(days) == 7
    assert days == sorted(days, key=lambda d: d["date"])
    assert all(set(d) == {"date", "approved", "manual_review", "rejected"} for d in days)
    assert days[-1]["approved"] >= 1
    avg = j["average_component_scores"]
    assert set(avg) == {"face_similarity", "voice_similarity", "call_score", "document_confidence"}
    assert avg["face_similarity"] is not None and avg["call_score"] is not None


def test_timestamps_are_utc_aware_on_sqlite():
    from datetime import datetime

    sid = _new()
    detail = client.get(f"/api/v1/sessions/{sid}").json()
    assert detail["created_at"].endswith(("Z", "+00:00"))
    assert datetime.fromisoformat(detail["created_at"].replace("Z", "+00:00")).utcoffset().total_seconds() == 0
    rows = client.get("/api/v1/sessions").json()
    row = next(r for r in (rows["items"] if isinstance(rows, dict) else rows) if r.get("id", r.get("session_id")) == sid)
    assert row["created_at"].endswith(("Z", "+00:00"))
    events = detail.get("events") or detail.get("audit_events")
    assert events and events[0]["created_at"].endswith(("Z", "+00:00"))
