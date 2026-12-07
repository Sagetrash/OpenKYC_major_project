from types import SimpleNamespace

import pytest

from backend.services import decision_service as ds
from backend.services.decision_service import evaluate


def S(**kw):
    base = dict(document_confidence=None, document_fields_found=None, document_expired=None, portrait_found=None,
                face_similarity=None, face_match=None, liveness_score=None, liveness_passed=None,
                voice_similarity=None, voice_match=None, call_score=None, call_voice_similarity=None)
    base.update(kw)
    return SimpleNamespace(**base)


def good(**kw):
    return S(document_confidence=0.95, document_fields_found=5, document_expired=False, portrait_found=True,
             face_similarity=0.5, face_match=True, liveness_score=90, liveness_passed=True,
             voice_similarity=0.8, voice_match=True, call_score=90, **kw)


def test_face_knots():
    assert ds.normalize_face(0.0) == 0
    assert ds.normalize_face(-0.3) == 0
    assert ds.normalize_face(0.3) == pytest.approx(60)
    assert ds.normalize_face(0.45) == pytest.approx(100)
    assert ds.normalize_face(0.9) == 100
    assert ds.normalize_face(0.15) == pytest.approx(30)


def test_voice_knots():
    assert ds.normalize_voice(0.3) == 0
    assert ds.normalize_voice(0.65) == pytest.approx(60)
    assert ds.normalize_voice(0.85) == pytest.approx(100)


def test_document_and_call():
    assert ds.normalize_document(1.0, 5, True) == pytest.approx(100)
    assert ds.normalize_document(0.5, 3, False) == pytest.approx(100 * (0.3 + 0.24) - 15)
    assert ds.normalize_document(0.0, 0, False) == 0
    assert ds.normalize_call(80, None) == 80
    assert ds.normalize_call(80, 0.85) == pytest.approx(0.7 * 80 + 30)


def test_full_approved():
    r = evaluate(good())
    assert r.decision == "approved"
    assert r.final_score >= 75
    assert r.breakdown["face"]["effective_weight"] == pytest.approx(0.30)
    assert sum(b["effective_weight"] for k, b in r.breakdown.items() if k in ds.WEIGHTS) == pytest.approx(1, abs=1e-3)


def _no_liveness():
    return good().__class__(**{**good().__dict__, "liveness_score": None, "liveness_passed": None})


def test_weight_renormalization_liveness_optional(monkeypatch):
    monkeypatch.setattr(ds.settings, "LIVENESS_REQUIRED", False)
    r = evaluate(_no_liveness())
    assert r.breakdown["liveness"]["effective_weight"] == 0
    assert r.breakdown["face"]["effective_weight"] == pytest.approx(0.30 / 0.90, abs=1e-3)
    assert "Liveness step not completed" in r.reasons
    assert r.decision == "approved"


def test_missing_liveness_caps_when_required(monkeypatch):
    monkeypatch.setattr(ds.settings, "LIVENESS_REQUIRED", True)
    r = evaluate(_no_liveness())
    assert r.decision == "manual_review"
    assert "liveness" in r.breakdown["required_steps"]


def test_expired_rejects():
    s = good(); s.document_expired = True
    r = evaluate(s)
    assert r.decision == "rejected" and "Document has expired" in r.reasons


def test_face_mismatch_rejects():
    s = good(); s.face_match = False
    assert evaluate(s).decision == "rejected"


def test_liveness_fail_rejects():
    s = good(); s.liveness_passed = False
    assert evaluate(s).decision == "rejected"


def test_voice_mismatch_caps():
    s = good(); s.voice_match = False
    assert evaluate(s).decision == "manual_review"


def test_low_call_caps():
    s = good(); s.call_score = 40
    assert evaluate(s).decision == "manual_review"


def test_face_missing_caps_review():
    s = good(); s.face_similarity = None; s.face_match = None
    r = evaluate(s)
    assert r.decision == "manual_review" and "Face step not completed" in r.reasons


def test_bands():
    # Document-only, no hard rule violation except missing => capped at review; low score => rejected
    s = S(document_confidence=0.1, document_fields_found=0, portrait_found=True)
    assert evaluate(s).decision == "rejected"
    s = S(document_confidence=0.7, document_fields_found=4)  # score 74
    assert evaluate(s).decision == "manual_review"
    assert ds._band(75) == "approved" and ds._band(50) == "manual_review" and ds._band(49.9) == "rejected"


def test_all_missing_rejected():
    r = evaluate(S())
    assert r.decision == "rejected" and r.final_score == 0
