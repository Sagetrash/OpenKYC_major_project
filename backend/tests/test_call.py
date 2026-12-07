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


# ---- transcript priority: typed > server Whisper > browser -------------------------------------

def _wav() -> bytes:
    t = np.arange(int(16000 * 2)) / 16000
    buf = io.BytesIO()
    sf.write(buf, (0.3 * np.sin(2 * np.pi * 220 * t)).astype("float32"), 16000, format="WAV")
    return buf.getvalue()


@pytest.fixture
def stt(monkeypatch):
    """Patch the transcriber used by call.py; set stt['text'] to control, stt['calls'] counts."""
    state = {"text": None, "calls": 0}

    def fake(_audio):
        state["calls"] += 1
        return state["text"]

    monkeypatch.setattr("backend.api.v1.call.transcribe_wav_bytes", fake)
    return state


def _year_question(client):
    sid = _session(client)
    qs = client.post("/api/v1/call/start", json={"session_id": sid}).json()["questions"]
    q = next(x for x in qs if "year" in x["text"].lower() or "born" in x["text"].lower())
    return sid, q["id"]


def _events_text(sid) -> list[str]:
    from backend.db.models import VerificationSession
    with database.SessionLocal() as db:
        s = db.get(VerificationSession, sid)
        return [str(e.detail) for e in s.events]


def _post(client, sid, qid, audio=True, **data):
    files = {"audio": ("a.wav", _wav(), "audio/wav")} if audio else None
    return client.post("/api/v1/call/answer", data={"session_id": sid, "question_id": qid, **data}, files=files)


def test_typed_beats_audio_and_browser(client, stt):
    stt["text"] = "nineteen seventy"
    sid, qid = _year_question(client)
    r = _post(client, sid, qid, typed_answer="nineteen ninety eight", transcript="nineteen sixty")
    j = r.json()
    assert j["correct"] is True and j["transcript_source"] == "typed"
    assert j["heard"] == "nineteen ninety eight"
    assert stt["calls"] == 0


def test_server_transcript_beats_browser(client, stt):
    stt["text"] = "I was born in nineteen ninety eight"
    sid, qid = _year_question(client)
    j = _post(client, sid, qid, transcript="nineteen seventy").json()
    assert j["correct"] is True and j["transcript_source"] == "server"
    assert j["heard"] == "I was born in nineteen ninety eight"
    assert stt["calls"] == 1
    # server transcript wrong, browser right -> still graded on server text
    stt["text"] = "nineteen seventy"
    j = _post(client, sid, qid, transcript="nineteen ninety eight").json()
    assert j["correct"] is False and j["transcript_source"] == "server"


@pytest.mark.parametrize("server_text", [None, "", "   "])
def test_empty_server_falls_back_to_browser(client, stt, server_text):
    stt["text"] = server_text
    sid, qid = _year_question(client)
    j = _post(client, sid, qid, transcript="nineteen ninety eight").json()
    assert stt["calls"] == 1
    assert j["correct"] is True and j["transcript_source"] == "browser"
    assert j["heard"] == "nineteen ninety eight"


def test_nothing_at_all(client, stt):
    sid, qid = _year_question(client)
    j = client.post("/api/v1/call/answer", data={"session_id": sid, "question_id": qid}).json()
    assert j["correct"] is False and j["transcript_source"] is None and j["heard"] is None
    assert stt["calls"] == 0
    # audio but transcriber and browser both empty
    j = _post(client, sid, qid).json()
    assert j["correct"] is False and j["transcript_source"] is None and j["heard"] is None


def test_no_leak_of_expected_or_heard(client, stt):
    stt["text"] = "my secret utterance nineteen ninety eight"
    sid, qid = _year_question(client)
    r = _post(client, sid, qid, transcript="zzzbrowser")
    assert r.status_code == 200
    low = r.text.lower()
    # expected year only appears if the user said it; the response must not carry any other secret
    for s in ("zx48271956", "1956", "passport"):
        assert s not in low
    r2 = _post(client, sid, qid, typed_answer="typedsecretword")
    assert "zx48271956" not in r2.text.lower()
    events = " ".join(_events_text(sid)).lower()
    assert events
    for s in SECRETS + ["secret utterance", "typedsecretword", "zzzbrowser"]:
        assert s.lower() not in events
