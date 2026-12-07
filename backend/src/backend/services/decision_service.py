# noqa: EXE002
"""Decision engine: fuses the per-step verification signals into one trust score.

Algorithm (see project report, "Algorithms Used")
------------------------------------------------
1. Normalise every signal to a common 0..100 scale (``normalize_*``).
2. Combine them with a weighted mean; steps that were not completed are dropped
   and the remaining weights are renormalised so they sum to 1.
3. Map the score to a decision band (approve / manual review / reject).
4. Apply hard rules that can only make the outcome stricter (caps/overrides),
   regardless of how high the weighted score is.
"""
from dataclasses import dataclass, field
from typing import Any

from backend.core.config import settings
from backend.db.models import SessionStatus, VerificationSession

WEIGHTS: dict[str, float] = {
    "document": 0.20,
    "face": 0.30,
    "voice": 0.20,
    "call": 0.20,
    "liveness": 0.10,
}
"""Relative importance of each vector. Face carries the most weight because it is the
strongest biometric link between the person and the ID; liveness is a small weight
because it mainly acts through its hard rule (spoof => reject)."""

APPROVE_THRESHOLD = 75.0
"""final_score at or above this => approved."""
REVIEW_THRESHOLD = 50.0
"""final_score at or above this (but below approve) => manual_review; below => rejected."""
CALL_MIN_SCORE = 50.0
CORE_REQUIRED_STEPS: frozenset[str] = frozenset({"document", "face", "voice", "call"})
"""Steps that must be completed for an automatic approval; a missing required step caps
the decision at manual_review. Liveness joins this set when settings.LIVENESS_REQUIRED
is true (a *failed* liveness check always rejects)."""


def required_steps() -> frozenset[str]:
    return CORE_REQUIRED_STEPS | ({"liveness"} if settings.LIVENESS_REQUIRED else frozenset())
"""An AI-call score below this caps the decision at manual_review."""

DOC_CONFIDENCE_WEIGHT = 0.6
DOC_FIELDS_WEIGHT = 0.4
DOC_FIELDS_TOTAL = 5
DOC_NO_PORTRAIT_PENALTY = 15.0
"""Document score = 100 * (0.6 * OCR/LLM confidence + 0.4 * fields_found/5), minus 15 if
no portrait could be located on the ID."""

CALL_SCORE_WEIGHT = 0.7
CALL_VOICE_WEIGHT = 0.3
"""Call score = 0.7 * conversation-quality score + 0.3 * calibrated speaker similarity
measured during the call (when available)."""

FACE_KNOTS_X = (0.0, 0.45)
FACE_PASS_SCORE = 60.0
VOICE_KNOTS_X = (0.30, 0.85)
VOICE_PASS_SCORE = 60.0
"""Piecewise-linear calibration of raw cosine similarity -> 0..100. Knots are
(low -> 0), (model decision threshold -> 60), (high -> 100). Raw cosine values are not
percentages, so this maps the model's own match threshold to a 'just passing' 60."""

_MANUAL = "manual_review"
_ORDER = {SessionStatus.REJECTED: 0, SessionStatus.MANUAL_REVIEW: 1, SessionStatus.APPROVED: 2}


@dataclass
class DecisionResult:
    final_score: float
    decision: str
    reasons: list[str] = field(default_factory=list)
    breakdown: dict[str, Any] = field(default_factory=dict)


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def piecewise_linear(x: float, knots: list[tuple[float, float]]) -> float:
    """Linear interpolation through sorted (x, y) knots, clamped at both ends."""
    if x <= knots[0][0]:
        return knots[0][1]
    for (x0, y0), (x1, y1) in zip(knots, knots[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return knots[-1][1]


def _face_knots() -> list[tuple[float, float]]:
    return [(FACE_KNOTS_X[0], 0.0), (settings.FACE_REC_THRESHOLD, FACE_PASS_SCORE), (FACE_KNOTS_X[1], 100.0)]


def _voice_knots() -> list[tuple[float, float]]:
    return [(VOICE_KNOTS_X[0], 0.0), (settings.VOICE_REC_THRESHOLD, VOICE_PASS_SCORE), (VOICE_KNOTS_X[1], 100.0)]


def normalize_face(similarity: float) -> float:
    return _clamp(piecewise_linear(similarity, _face_knots()))


def normalize_voice(similarity: float) -> float:
    return _clamp(piecewise_linear(similarity, _voice_knots()))


def normalize_document(confidence: float, fields_found: int | None, portrait_found: bool | None) -> float:
    fields = _clamp(float(fields_found or 0), 0, DOC_FIELDS_TOTAL)
    score = 100 * (DOC_CONFIDENCE_WEIGHT * _clamp(confidence, 0, 1) + DOC_FIELDS_WEIGHT * fields / DOC_FIELDS_TOTAL)
    if portrait_found is False:
        score -= DOC_NO_PORTRAIT_PENALTY
    return _clamp(score)


def normalize_call(call_score: float, call_voice_similarity: float | None) -> float:
    if call_voice_similarity is None:
        return _clamp(call_score)
    return _clamp(CALL_SCORE_WEIGHT * call_score + CALL_VOICE_WEIGHT * normalize_voice(call_voice_similarity))


def _band(score: float) -> str:
    if score >= APPROVE_THRESHOLD:
        return SessionStatus.APPROVED
    if score >= REVIEW_THRESHOLD:
        return SessionStatus.MANUAL_REVIEW
    return SessionStatus.REJECTED


def evaluate(s: VerificationSession) -> DecisionResult:
    """Pure function: compute score, decision, reasons and breakdown for a session."""
    # (raw, normalised score) per vector, None when the step was not completed.
    vectors: dict[str, tuple[float, float] | None] = {
        "document": (s.document_confidence, normalize_document(s.document_confidence, s.document_fields_found, s.portrait_found))
        if s.document_confidence is not None else None,
        "face": (s.face_similarity, normalize_face(s.face_similarity)) if s.face_similarity is not None else None,
        "liveness": (s.liveness_score, _clamp(s.liveness_score)) if s.liveness_score is not None else None,
        "voice": (s.voice_similarity, normalize_voice(s.voice_similarity)) if s.voice_similarity is not None else None,
        "call": (s.call_score, normalize_call(s.call_score, s.call_voice_similarity)) if s.call_score is not None else None,
    }
    present = {k: v for k, v in vectors.items() if v is not None}
    total_w = sum(WEIGHTS[k] for k in present)

    breakdown: dict[str, Any] = {}
    final = 0.0
    for name, w in WEIGHTS.items():
        v = vectors[name]
        if v is None:
            breakdown[name] = {"raw": None, "score": None, "weight": w, "effective_weight": 0.0, "contribution": 0.0}
            continue
        eff = w / total_w
        contrib = v[1] * eff
        final += contrib
        breakdown[name] = {
            "raw": round(v[0], 4), "score": round(v[1], 2), "weight": w,
            "effective_weight": round(eff, 4), "contribution": round(contrib, 2),
        }
    final = round(_clamp(final), 2)
    breakdown["thresholds"] = {
        "face_similarity": settings.FACE_REC_THRESHOLD,
        "voice_similarity": settings.VOICE_REC_THRESHOLD,
        "call_min_score": CALL_MIN_SCORE,
    }
    breakdown["required_steps"] = sorted(required_steps())
    breakdown["bands"] = {"approved": APPROVE_THRESHOLD, "manual_review": REVIEW_THRESHOLD}

    reasons: list[str] = []
    if not present:
        reasons.append("No verification steps were completed")
        return DecisionResult(0.0, SessionStatus.REJECTED, reasons, breakdown)

    decision = _band(final)
    required = required_steps()
    cap_to_review = False
    reject = False

    # Document
    if vectors["document"] is None:
        reasons.append("Document step not completed")
        cap_to_review = cap_to_review or "document" in required
    else:
        reasons.append(f"Document read with {round((s.document_confidence or 0) * 100)}% confidence "
                       f"({s.document_fields_found or 0}/{DOC_FIELDS_TOTAL} fields)")
        if s.portrait_found is False:
            reasons.append("No portrait found on the document")
    if s.document_expired is True:
        reasons.append("Document has expired")
        reject = True
    elif s.document_expired is False:
        reasons.append("Document is within its validity period")
    # Face
    if vectors["face"] is None:
        reasons.append("Face step not completed")
        cap_to_review = cap_to_review or "face" in required
    elif s.face_match is False:
        reasons.append(f"Face does not match ID photo (similarity {s.face_similarity:.2f})")
        reject = True
    else:
        reasons.append(f"Face matches ID photo (similarity {s.face_similarity:.2f})")
    # Liveness
    if vectors["liveness"] is None:
        reasons.append("Liveness step not completed")
        cap_to_review = cap_to_review or "liveness" in required
    elif s.liveness_passed is False:
        reasons.append("Liveness check failed")
        reject = True
    else:
        reasons.append(f"Liveness check passed (score {s.liveness_score:.0f})")
    # Voice
    if vectors["voice"] is None:
        reasons.append("Voice step not completed")
        cap_to_review = cap_to_review or "voice" in required
    elif s.voice_match is False:
        reasons.append(f"Voice does not match enrollment (similarity {s.voice_similarity:.2f})")
        cap_to_review = True
    else:
        reasons.append(f"Voice matches enrollment (similarity {s.voice_similarity:.2f})")
    # Call
    if vectors["call"] is None:
        reasons.append("AI call step not completed")
        cap_to_review = cap_to_review or "call" in required
    elif (s.call_score or 0) < CALL_MIN_SCORE:
        reasons.append(f"AI call score is low ({s.call_score:.0f}/100)")
        cap_to_review = True
    else:
        reasons.append(f"AI call knowledge check scored {s.call_score:.0f}/100")

    if reject:
        decision = SessionStatus.REJECTED
    elif cap_to_review and _ORDER[decision] > _ORDER[_MANUAL]:
        decision = SessionStatus.MANUAL_REVIEW
    return DecisionResult(final, decision, reasons, breakdown)
