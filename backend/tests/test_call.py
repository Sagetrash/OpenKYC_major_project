# noqa: EXE002
import io

import numpy as np
import pytest
import soundfile as sf
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.v1.call import router as call_router
from backend.api.v1.sessions import router as sessions_router
from backend.core.config import settings
from backend.db import database
from backend.services.call_service import grade_deterministic, normalize_text

IDENTITY = {
    "full_name": "Priya Sharma",
    "dob": "14-03-1998",
    "document_number": "ZX48271956",
    "expiry_date": "01-01-2030",
    "issuing_country": "IND",
    "document_type": "Passport",
}
SECRETS = ["1998", "1956", "ZX48271956", "passport"]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    database.init_db()
    app = FastAPI()
    app.include_router(sessions_router, prefix="/api/v1")
    app.include_router(call_router, prefix="/api/v1")
    return TestClient(app)


def _session(client, identity=IDENTITY) -> str:
    sid = client.post("/api/v1/sessions").json()["session_id"]
    if identity is not None:
        with database.SessionLocal() as db:
            from backend.db.models import VerificationSession
            s = db.get(VerificationSession, sid)
            s.transient_identity = identity
            db.commit()
    return sid


@pytest.mark.parametrize("text,expected", [
    ("nineteen ninety eight", "1998"),
    ("two thousand three", "2003"),
    ("four five six seven", "4567"),
    ("twenty twenty four", "2024"),
    ("it was Nineteen-Ninety-Eight!", "it was 1998"),
    ("one nine nine eight", "1998"),
])
def test_normalize(text, expected):
    assert normalize_text(text) == expected


def test_grading_kinds():
    assert grade_deterministic("year", "1998", "I was born in nineteen ninety eight")
    assert not grade_deterministic("year", "1998", "nineteen ninety nine")
    assert grade_deterministic("last4", "1956", "one nine five six")
    assert grade_deterministic("last4", "1956", "nineteen fifty six")
    assert not grade_deterministic("last4", "1956", "one nine five seven")
    assert grade_deterministic("month", "3", "March")
    assert grade_deterministic("month", "3", "three")
    assert not grade_deterministic("month", "3", "april")
    for ans in ("India", "Bharat", "ind", "Republic of India"):
        assert grade_deterministic("country", "IND", ans)
    assert grade_deterministic("country", "United States", "America")
    assert grade_deterministic("country", "GBR", "the UK")
    assert grade_deterministic("country", "India", "Indai")
    assert not grade_deterministic("country", "IND", "Germany")
    assert grade_deterministic("doctype", "Passport", "my passport")
    assert grade_deterministic("doctype", "Driving License", "driver licence")
    assert not grade_deterministic("doctype", "Passport", "aadhaar")
    assert not grade_deterministic("year", "1998", "")


def test_full_flow(client):
    sid = _session(client)
    r = client.post("/api/v1/call/start", json={"session_id": sid})
    assert r.status_code == 200
    body = r.json()
    assert len(body["questions"]) == 3 and body["greeting"]
    assert "Priya" in body["greeting"]
    low = r.text.lower()
    assert not any(s.lower() in low for s in SECRETS)
    assert [set(q) for q in body["questions"]] == [{"id", "text"}] * 3

    answers = ["nineteen ninety eight", "one nine five six", "Bharat"]
    wrong = {2: "France"}
    outs = []
    for i, q in enumerate(body["questions"]):
        t = wrong.get(i, answers[i])
        a = client.post("/api/v1/call/answer", data={
            "session_id": sid, "question_id": q["id"], "transcript": t})
        assert a.status_code == 200
        j = a.json()
        assert j["voice_similarity"] is None and j["voice_match"] is None
        assert not any(s.lower() in a.text.lower() for s in SECRETS)
        outs.append(j["correct"])
    assert outs == [True, True, False]

    c = client.post("/api/v1/call/complete", json={"session_id": sid})
    assert c.status_code == 200
    cj = c.json()
    assert cj["call_score"] == pytest.approx(66.67, abs=0.01)
    assert cj["total"] == 3 and cj["answered"] == 3 and cj["correct"] == 2
    assert cj["call_voice_similarity"] is None
    assert not any(s.lower() in c.text.lower() for s in SECRETS)

    detail = client.get(f"/api/v1/sessions/{sid}").json()
    assert detail["call_score"] == pytest.approx(66.67, abs=0.01)
    assert not any(s.lower() in str(detail).lower() for s in ["1956", "bharat"])
    types = [e["event_type"] for e in detail["events"]] if "events" in detail else []
    if types:
        assert "call_started" in types and "call_completed" in types


def test_unanswered_counts_incorrect_and_restart(client):
    sid = _session(client)
    client.post("/api/v1/call/start", json={"session_id": sid})
    c = client.post("/api/v1/call/complete", json={"session_id": sid}).json()
    assert c["call_score"] == 0 and c["answered"] == 0
    client.post("/api/v1/call/start", json={"session_id": sid})
    with database.SessionLocal() as db:
        from backend.db.models import VerificationSession
        assert db.get(VerificationSession, sid).transient_call_state["answers"] == {}


def test_audio_path(client):
    sid = _session(client)
    with database.SessionLocal() as db:
        from backend.db.models import VerificationSession
        emb = np.random.default_rng(0).normal(size=192)
        db.get(VerificationSession, sid).transient_voice_embedding = (emb / np.linalg.norm(emb)).tolist()
        db.commit()
    q = client.post("/api/v1/call/start", json={"session_id": sid}).json()["questions"][0]
    t = np.arange(32000) / 16000
    buf = io.BytesIO()
    sf.write(buf, (0.3 * np.sin(2 * np.pi * 220 * t)).astype("float32"), 16000, format="WAV")
    a = client.post("/api/v1/call/answer",
                    data={"session_id": sid, "question_id": q["id"], "transcript": "nineteen ninety eight"},
                    files={"audio": ("a.wav", buf.getvalue(), "audio/wav")})
    assert a.status_code == 200
    j = a.json()
    assert (j["voice_similarity"] is None) == (j["voice_match"] is None)


def test_errors(client):
    sid = _session(client, identity=None)
    assert client.post("/api/v1/call/start", json={"session_id": sid}).status_code == 400
    assert client.post("/api/v1/call/start", json={"session_id": "nope"}).status_code == 404
    sid = _session(client)
    r = client.post("/api/v1/call/answer", data={"session_id": sid, "question_id": "q1", "transcript": "x"})
    assert r.status_code == 409
    assert client.post("/api/v1/call/complete", json={"session_id": sid}).status_code == 409
    client.post("/api/v1/call/start", json={"session_id": sid})
    r = client.post("/api/v1/call/answer", data={"session_id": sid, "question_id": "q9", "transcript": "x"})
    assert r.status_code == 404


def test_fallback_fields(client):
    sid = _session(client, {"full_name": "A B", "document_type": "Passport", "dob": "05-11-1990"})
    qs = client.post("/api/v1/call/start", json={"session_id": sid}).json()["questions"]
    assert len(qs) == 3
