# Chapter 5: Testing and Results

## 5.1 Test Plan

Testing covers four levels: (1) **Back-end unit and API tests** (`pytest` with FastAPI `TestClient` and SQLite, with `GEMINI_API_KEY` cleared and STT monkeypatched in priority tests); (2) **Front-end static checks** (`tsc -b && vite build` and `oxlint`); (3) **Manual E2E browser testing** across happy and error paths; and (4) **Planned biometric evaluation** on LFW [17] and LibriSpeech [18].

## 5.2 Test Cases

### 5.2.1 Manual End-to-End Test Cases

The six scenarios in Table 5.1 were run by hand in the browser against a local deployment, covering the happy path and the main error paths.

**Table 5.1: Manual end-to-end test scenarios**

| ID | Scenario | Expected behaviour | Outcome |
|---|---|---|---|
| E2E-01 | Happy-path 5-step flow | Trust score $\ge 75$, decision `approved`, transient PII wiped | Pass ($\approx 92.8$) |
| E2E-02 | Missing face in selfie | Server returns `"no face detected"`; retry allowed | Pass |
| E2E-03 | Voice clip $< 1$ s | Server rejects short clip; prompts re-recording | Pass |
| E2E-04 | Typed answer in AI call | Typed text bypasses STT and is graded deterministically | Pass |
| E2E-05 | Gemini 503 overload | `generate_with_fallback` retries fallback models transparently | Pass |
| E2E-06 | Admin KeyGate & finalised 409 | Wrong key returns 401; finalised session rejects edits with 409 | Pass |

### 5.2.2 Automated Back-End Test Cases

Running `uv run pytest -q tests` in `backend/` passes all **41 test cases** across three test files (Table 5.2).

**Table 5.2: Automated back-end test suite summary (41 tests passing)**

| Group | Test file | Count | What is verified | Status |
|---|---|---|---|---|
| Calibration knots | `test_decision.py` | 3 | Piecewise-linear clamping, 60-point pass knots ($0.30, 0.65$), doc portrait penalty ($-15$), call voice blend | Pass |
| Weight fusion | `test_decision.py` | 3 | Full 5-vector approval ($\ge 75$), weight renormalisation ($0.30/0.90$), `LIVENESS_REQUIRED` cap | Pass |
| Hard rules & bands | `test_decision.py` | 8 | Reject overrides (expired, face, liveness), manual-review caps (voice, call $< 50$, missing step), band boundaries ($75/50$), empty session ($0$) | Pass |
| Number normalisation | `test_call.py` | 6 | Spoken years/digits (`"nineteen ninety eight"` → `"1998"`, `"two thousand three"` → `"2003"`, `"twenty twenty four"` → `"2024"`) | Pass |
| Deterministic grading | `test_call.py` | 1 | `year`, `last4`, `month`, `country` aliases/fuzzy match, `doctype` keywords, empty input | Pass |
| Call flow & audio | `test_call.py` | 5 | `start`→`answer`→`complete`, 16 kHz WAV speaker check, HTTP 400/404/409 errors, 3-question fallback | Pass |
| Transcript priority & privacy | `test_call.py` | 7 | Priority `typed > server > browser`, unheard handling, zero leakage of secrets/utterances in responses or audit events | Pass |
| Session lifecycle & PII wipe | `test_sessions_api.py` | 3 | Idempotent `/finalize`, `transient_*` columns set to `NULL`, single `session_finalized` event, 404s | Pass |
| Admin API & UTC | `test_sessions_api.py` | 5 | Pagination/status filter, 401/200 `X-Admin-Key` gate, 7-day trend & averages, UTC-aware SQLite timestamps | Pass |

## 5.3 Output Screenshots

Figures 5.1 to 5.11 show the application screens captured from a complete local verification run and the administrator console.

![Figure 5.1: Landing screen](../screenshots/landing.png)
![Figure 5.2: Document upload & OCR](../screenshots/document.png)
![Figure 5.3: Live selfie capture](../screenshots/selfie.png)
![Figure 5.4: Face verification result](../screenshots/face_result.png)
![Figure 5.5: Voice enrolment & result](../screenshots/voice.png)
![Figure 5.6: AI verification call](../screenshots/call.png)
![Figure 5.7: AI call summary](../screenshots/call_summary.png)
![Figure 5.8: Final decision](../screenshots/decision.png)
![Figure 5.9: Tech Inspector drawer](../screenshots/inspector.png)
![Figure 5.10: Admin dashboard](../screenshots/admin_dashboard.png)
![Figure 5.11: Session detail drawer](../screenshots/session_drawer.png)

## 5.4 Performance Analysis

- **Automated verification:** All **41** back-end tests pass, and the front-end build and lint (`oxlint`) pass with **0 errors and 0 warnings**.
- **Speech transcription latency:** On the CPU-only development laptop (Intel Core i5-1035G4), first load of faster-whisper `base.en` (including weight download) takes **≈56 s** in the background `lifespan` thread; transcription then takes **≈0.6–0.7 s per answer**.
- **Sample E2E run & API resilience:** A verified end-to-end run achieved **OCR confidence 0.98** and an **approved** decision with a trust score of **≈92.8**. Free-tier Gemini 503 overloads were handled by `generate_with_fallback`.

### 5.4.1 Planned Biometric Error-Rate Evaluation

Threshold calibration on public datasets has not yet been executed. The planned protocol evaluates `face_service.py` on **LFW** [17] and `voice_service.py` on **LibriSpeech** (`test-clean`) [18] per ISO/IEC 19795-1 [19] (Table 5.3).

**Table 5.3: Planned biometric error-rate evaluation on public datasets**

| Modality | Pipeline | Dataset | Current threshold | FAR | FRR | EER | Threshold at EER |
|---|---|---|---|---|---|---|---|
| Face | YuNet + SFace (128-d) | LFW [17] | $0.30$ | *Pending* | *Pending* | *Pending* | *Pending* |
| Speaker | ECAPA-TDNN (192-d) | LibriSpeech [18] | $0.65$ | *Pending* | *Pending* | *Pending* | *Pending* |
