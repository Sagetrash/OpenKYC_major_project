# Appendices

## Appendix A: User Manual

### A.1 Applicant Verification Flow

1. **Prerequisites.** Open the OpenKYC web application in a modern browser (Chrome, Edge, or Firefox) over HTTPS or `localhost`. Ensure a working camera, microphone, speakers, and a clear identity document are available.
2. **Landing screen.** Review the checklist of required items and select **Start Verification**. The browser creates a new verification session (`POST /api/v1/sessions`) and opens Step 1.
3. **Step 1 — Document upload.** Drag and drop or select a clear photograph of an identity document. The server extracts identity fields via Gemini OCR and crops the portrait via YuNet. Inspect the extracted fields and portrait preview, then proceed to Step 2 (or upload a clearer image if extraction fails).
4. **Step 2 — Selfie capture.** Grant camera permission when prompted, align your face inside the on-screen guide, and capture a selfie. The server compares the live selfie against the document image using YuNet + SFace. Review the similarity score and match status, then proceed to Step 3.
5. **Step 3 — Voice enrolment.** Grant microphone permission, record the displayed enrolment phrase (at least 1 second), and then record the verification clip. The server computes 192-d ECAPA-TDNN embeddings and reports the cosine similarity.
6. **Step 4 — AI verification call.** Listen to the compliance agent's greeting and each of the three spoken questions. Speak your answer clearly; the client's voice activity detector automatically stops recording after 1.5 s of silence (or at 15 s). A typed-answer input and a skip button are available if microphone conditions are poor. After the third question, review the call summary.
7. **Step 5 — Final decision.** The application calls `/finalize`, displays the calibrated 0–100 trust score, the outcome (`approved`, `manual_review`, or `rejected`), the per-vector breakdown, and the human-readable reasons. Select **Download JSON** to save a copy of the non-identifying report, or open the **Tech Inspector** drawer to inspect the score breakdown and audit events.

### A.2 Administrator Console

1. Navigate to `#/admin` in the browser.
2. If `ADMIN_API_KEY` is configured on the server, enter the key in the **KeyGate** prompt; the key is stored in `sessionStorage` for the current tab only.
3. Review the KPI summary tiles, the seven-day stacked decision chart, and the signal-quality averages.
4. Filter the sessions table by status (`approved`, `manual_review`, `rejected`, `in_progress`) and click any row to open the **Session Drawer** with its full breakdown, reasons, and audit timeline.

## Appendix B: List of Screenshots

All user-interface screenshots are referenced from Section 5.3 and stored under `docs/report/screenshots/`:

| Figure | Screen | Placeholder file path |
|---|---|---|
| Figure 5.1 | Landing screen | `docs/report/screenshots/landing.png` |
| Figure 5.2 | Document upload and OCR result | `docs/report/screenshots/document.png` |
| Figure 5.3 | Live selfie capture | `docs/report/screenshots/selfie.png` |
| Figure 5.4 | Face verification result | `docs/report/screenshots/face_result.png` |
| Figure 5.5 | Voice enrolment and verification result | `docs/report/screenshots/voice.png` |
| Figure 5.6 | AI verification call in progress | `docs/report/screenshots/call.png` |
| Figure 5.7 | AI call summary | `docs/report/screenshots/call_summary.png` |
| Figure 5.8 | Final decision and score breakdown | `docs/report/screenshots/decision.png` |
| Figure 5.9 | Technical Inspector drawer | `docs/report/screenshots/inspector.png` |
| Figure 5.10 | Administrator dashboard | `docs/report/screenshots/admin_dashboard.png` |
| Figure 5.11 | Administrator session detail drawer | `docs/report/screenshots/session_drawer.png` |

## Appendix C: Selected Code Listings

### Listing C.1: Piecewise-linear calibration and weighted decision fusion (`backend/src/backend/services/decision_service.py`)

```python
def piecewise_linear(x: float, knots: list[tuple[float, float]]) -> float:
    """Linear interpolation through sorted (x, y) knots, clamped at both ends."""
    if x <= knots[0][0]:
        return knots[0][1]
    for (x0, y0), (x1, y1) in zip(knots, knots[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return knots[-1][1]
```

### Listing C.2: Injection-resistant answer grading (`backend/src/backend/services/call_service.py`)

```python
LLM_JUDGED_KINDS = frozenset({"country", "doctype"})

def grade_answer(kind: str, question: str, expected: str, transcript: str) -> bool:
    if grade_deterministic(kind, expected, transcript):
        return True
    if kind in LLM_JUDGED_KINDS and transcript.strip():
        return grade_with_gemini(question, expected, transcript)
    return False
```

### Listing C.3: Retryable Gemini model fallback (`backend/src/backend/services/gemini_client.py`)

```python
_RETRYABLE = {429, 500, 503, 504}

def generate_with_fallback(primary_model: str, contents, config=None):
    models = [primary_model] + [m for m in settings.GEMINI_FALLBACK_MODELS if m != primary_model]
    last_exc = None
    for model in models:
        try:
            return get_client().models.generate_content(model=model, contents=contents, config=config)
        except errors.APIError as e:
            last_exc = e
            if getattr(e, "code", None) not in _RETRYABLE:
                raise
    assert last_exc is not None
    raise last_exc
```
