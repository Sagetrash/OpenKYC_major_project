# Chapter 5: Testing and Results

## 5.1 Test Plan

Testing of OpenKYC was organised into four levels: unit and integration testing of the back end, static checking and bundling of the front end, manual end-to-end verification in the browser, and a planned biometric error-rate evaluation on public datasets.

1. **Back-end unit and API integration tests.** The `pytest` suite under `backend/tests/` exercises the three modules that hold the core logic and state transitions: the decision engine (`test_decision.py`), the AI verification call pipeline (`test_call.py`), and the session and administrator API (`test_sessions_api.py`). HTTP tests run through FastAPI's `TestClient` against an embedded SQLite database. External Gemini calls are disabled by clearing `GEMINI_API_KEY` in the test fixture so that template phrasing and deterministic grading run offline without quota or network flakiness; Whisper transcription is monkeypatched in the transcript-priority tests so that every priority branch is exercised deterministically.
2. **Front-end static checks and build.** TypeScript type-checking (`tsc -b`), Vite production bundling (`vite build`), and linting (`oxlint`) verify that the React 19 application compiles cleanly with zero errors and no lint warnings.
3. **Manual end-to-end verification.** The full five-step applicant flow and the administrator dashboard are exercised in a desktop browser with a webcam, a microphone, and a sample identity document, covering both the happy path and common failure modes (denied permissions, missing face, short audio, typed fallback, and Gemini 503 overload fallback).
4. **Biometric accuracy evaluation (planned).** Because the face threshold ($\tau_{face}=0.20$) and voice threshold ($\tau_{voice}=0.65$) were chosen on a small number of development samples, a reproducible evaluation protocol on Labeled Faces in the Wild (LFW) [17] and LibriSpeech [18] is defined in Section 5.4.4 to measure FAR, FRR, and EER.

## 5.2 Test Cases

### 5.2.1 Automated Back-End Test Cases

Running `uv run pytest -q tests` in `backend/` executes 41 test cases across the three test files, all of which pass. Table 5.1 summarises these automated test cases.

**Table 5.1: Automated back-end test cases (41 tests passing)**

| ID | Test file and case | Objective / Condition | Expected outcome | Status |
|---|---|---|---|---|
| TC-01 | `test_decision.py::test_face_knots` | Face cosine similarities $-0.3, 0.0, 0.1, 0.2, 0.45, 0.9$ | Clamped at $0$ and $100$; $0.1 \mapsto 30$, $0.2 \mapsto 60$, $0.45 \mapsto 100$ | Pass |
| TC-02 | `test_decision.py::test_voice_knots` | Voice cosine similarities $0.30, 0.65, 0.85$ | Mapped to $0, 60, 100$ respectively | Pass |
| TC-03 | `test_decision.py::test_document_and_call` | Document $(1.0, 5, \text{True})$, $(0.5, 3, \text{False})$, $(0.0, 0, \text{False})$; call $(80, \text{None})$, $(80, 0.85)$ | Document scores $100, 39, 0$; call scores $80, 86$ | Pass |
| TC-04 | `test_decision.py::test_full_approved` | Complete `good()` session with all five vectors passing | Decision `approved`, score $\ge 75$, face effective weight $0.30$, weights sum to $1.0$ | Pass |
| TC-05 | `test_decision.py::test_weight_renormalization_liveness_optional` | Liveness absent, `LIVENESS_REQUIRED=false` | Liveness weight $0$, face effective weight $0.30/0.90$, decision `approved` | Pass |
| TC-06 | `test_decision.py::test_missing_liveness_caps_when_required` | Liveness absent, `LIVENESS_REQUIRED=true` | Decision capped at `manual_review`; `liveness` in `required_steps` | Pass |
| TC-07 | `test_decision.py::test_expired_rejects` | `document_expired=True` on otherwise good session | Hard-rule override to `rejected`; reason `"Document has expired"` | Pass |
| TC-08 | `test_decision.py::test_face_mismatch_rejects` | `face_match=False` on otherwise good session | Hard-rule override to `rejected` | Pass |
| TC-09 | `test_decision.py::test_liveness_fail_rejects` | `liveness_passed=False` on otherwise good session | Hard-rule override to `rejected` | Pass |
| TC-10 | `test_decision.py::test_voice_mismatch_caps` | `voice_match=False` on otherwise good session | Hard-rule cap at `manual_review` | Pass |
| TC-11 | `test_decision.py::test_low_call_caps` | `call_score=40` ($< 50$) on otherwise good session | Hard-rule cap at `manual_review` | Pass |
| TC-12 | `test_decision.py::test_face_missing_caps_review` | Face step omitted (`face_similarity=None`) | Hard-rule cap at `manual_review`; reason `"Face step not completed"` | Pass |
| TC-13 | `test_decision.py::test_bands` | Band boundaries $75, 50, 49.9$ and partial sessions | `approved` $\ge 75$, `manual_review` $\ge 50$, `rejected` $< 50$ | Pass |
| TC-14 | `test_decision.py::test_all_missing_rejected` | Empty session with no completed vectors | Decision `rejected`, `final_score == 0.0` | Pass |
| TC-15–20 | `test_call.py::test_normalize` (6 cases) | Spoken number strings (`"nineteen ninety eight"`, `"two thousand three"`, `"four five six seven"`, `"twenty twenty four"`, `"it was Nineteen-Ninety-Eight!"`, `"one nine nine eight"`) | Normalised to `"1998"`, `"2003"`, `"4567"`, `"2024"`, `"it was 1998"`, `"1998"` | Pass |
| TC-21 | `test_call.py::test_grading_kinds` | Deterministic grading for `year`, `last4`, `month`, `country` (aliases + fuzzy), `doctype` (keywords), and empty input | Expected booleans returned; empty transcript returns `False` | Pass |
| TC-22 | `test_call.py::test_full_flow` | `call/start` -> 3 `call/answer` (2 right, 1 wrong) -> `call/complete` -> `GET /sessions/{id}` | `call_score` $\approx 66.67$; no secret strings in responses; audit events logged | Pass |
| TC-23 | `test_call.py::test_unanswered_counts_incorrect_and_restart` | Complete call with 0 answers; restart call | `call_score == 0`; restart clears `answers` in transient call state | Pass |
| TC-24 | `test_call.py::test_audio_path` | 2-second 16 kHz WAV uploaded with stored 192-d enrolment embedding | HTTP 200; speaker similarity consistency (`voice_similarity` and `voice_match` both set or both null) | Pass |
| TC-25 | `test_call.py::test_errors` | Missing document (400), unknown session (404), answer/complete before start (409), unknown question (404) | Exact HTTP error status codes returned | Pass |
| TC-26 | `test_call.py::test_fallback_fields` | Identity with only name, document type, and DOB | 3 challenge questions still constructed | Pass |
| TC-27 | `test_call.py::test_typed_beats_audio_and_browser` | Typed answer, audio, and browser transcript all supplied | Typed answer graded (`transcript_source == "typed"`); STT not invoked | Pass |
| TC-28 | `test_call.py::test_server_transcript_beats_browser` | Server Whisper transcript and differing browser transcript | Server transcript graded (`transcript_source == "server"`) | Pass |
| TC-29–31 | `test_call.py::test_empty_server_falls_back_to_browser` (3 cases) | Server STT returns `None`, `""`, or `"   "` | Falls back to browser transcript (`transcript_source == "browser"`) | Pass |
| TC-32 | `test_call.py::test_nothing_at_all` | Neither typed text, audio, nor transcript; and audio with empty STT | Graded `False`, `transcript_source == None`, `heard == None` | Pass |
| TC-33 | `test_call.py::test_no_leak_of_expected_or_heard` | Transcripts and typed answers containing marker strings | Neither expected answers nor utterances appear in API responses or audit events | Pass |
| TC-34 | `test_sessions_api.py::test_finalize_flow_and_idempotency` | Finalise complete session, then call `finalize` a second time | Approved; `transient_*` columns wiped to `NULL`; second call returns identical result and 1 `session_finalized` event | Pass |
| TC-35 | `test_sessions_api.py::test_finalize_empty_rejected` | Finalise newly created empty session | Decision `rejected` | Pass |
| TC-36 | `test_sessions_api.py::test_list_and_stats` | Paginated `GET /sessions`, status filter, `GET /sessions/stats` | Pagination, filter, totals, and average trust score match database state | Pass |
| TC-37 | `test_sessions_api.py::test_404` | `GET` and `POST finalize` on non-existent session ID | HTTP 404 | Pass |
| TC-38 | `test_sessions_api.py::test_admin_key_required_when_set` | `ADMIN_API_KEY="s3cret"` with missing, wrong, and valid `X-Admin-Key` | Admin routes return 401 without valid key and 200 with it; applicant flow remains open | Pass |
| TC-39 | `test_sessions_api.py::test_admin_open_when_key_unset` | `ADMIN_API_KEY=""` | Admin routes return 200 without header | Pass |
| TC-40 | `test_sessions_api.py::test_stats_extended_fields` | Finalised approved session followed by `GET /sessions/stats` | 7-day sorted decision series and `average_component_scores` returned | Pass |
| TC-41 | `test_sessions_api.py::test_timestamps_are_utc_aware_on_sqlite` | Create session on SQLite and inspect `created_at` in detail, list, and events | All timestamps end with `Z` or `+00:00` (UTC offset 0) | Pass |

### 5.2.2 Manual End-to-End Test Cases

Table 5.2 records the manual browser test scenarios used to verify the integrated system.

**Table 5.2: Manual end-to-end test scenarios**

| ID | Scenario | Steps | Expected behaviour | Observed outcome |
|---|---|---|---|---|
| E2E-01 | Complete happy-path verification | Start session, upload clear ID, capture matching selfie, record two matching voice clips, answer 3 call questions aloud, finalise | All steps pass; trust score $\ge 75$; decision `approved`; transient PII wiped | Pass (trust score $\approx 92.8$ on sample run) |
| E2E-02 | Missing face in selfie | Capture frame with camera covered or no face in frame | Server returns `error: "no face detected"`; UI allows retry without advancing | Pass |
| E2E-03 | Voice clip shorter than 1 s | Stop recording immediately ($< 1$ s) | Server rejects clip (`invalid or too-short audio`); UI prompts re-recording | Pass |
| E2E-04 | Typed fallback during AI call | Type answer in the fallback input box during a question | Typed answer takes priority over audio; graded deterministically | Pass |
| E2E-05 | Gemini 503 overload | Primary model `gemini-3.1-flash-lite` returns HTTP 503 | `generate_with_fallback` retries `gemini-2.5-flash` / `gemini-flash-latest` transparently | Pass |
| E2E-06 | Admin dashboard access control | Open `#/admin` with `ADMIN_API_KEY` set; enter wrong key, then valid key | KeyGate rejects wrong key (401) and loads stats, chart, and table on valid key | Pass |
| E2E-07 | Finalised session immutability | Attempt to upload or answer on an already-finalised session | Server returns HTTP 409 Conflict; wiped transient columns remain `NULL` | Pass |

## 5.3 Output Screenshots

Figures 5.1 to 5.11 show placeholders for the captured user-interface screens covering the full applicant journey, the technical inspector, and the administrator console. Each image is to be placed at the path indicated in its caption prior to final submission.

![Figure 5.1: Landing screen (`docs/report/screenshots/landing.png`)](../screenshots/landing.png)

![Figure 5.2: Document upload and OCR extraction result (`docs/report/screenshots/document.png`)](../screenshots/document.png)

![Figure 5.3: Live selfie capture screen (`docs/report/screenshots/selfie.png`)](../screenshots/selfie.png)

![Figure 5.4: Face verification result (`docs/report/screenshots/face_result.png`)](../screenshots/face_result.png)

![Figure 5.5: Voice enrolment and verification result (`docs/report/screenshots/voice.png`)](../screenshots/voice.png)

![Figure 5.6: AI verification call in progress (`docs/report/screenshots/call.png`)](../screenshots/call.png)

![Figure 5.7: AI call summary screen (`docs/report/screenshots/call_summary.png`)](../screenshots/call_summary.png)

![Figure 5.8: Final decision and score breakdown (`docs/report/screenshots/decision.png`)](../screenshots/decision.png)

![Figure 5.9: Technical Inspector drawer (`docs/report/screenshots/inspector.png`)](../screenshots/inspector.png)

![Figure 5.10: Administrator dashboard (`docs/report/screenshots/admin_dashboard.png`)](../screenshots/admin_dashboard.png)

![Figure 5.11: Administrator session detail and audit drawer (`docs/report/screenshots/session_drawer.png`)](../screenshots/session_drawer.png)

## 5.4 Performance Analysis

### 5.4.1 Automated Test Suite and Build Verification

All 41 back-end tests pass under `uv run pytest -q tests`. On the front end, `bun run build` (`tsc -b && vite build`) and `bun run lint` (`oxlint`) complete with zero errors and no warnings.

### 5.4.2 Speech Transcription Latency

On the CPU-only development machine (Intel Core i5-1035G4, no GPU), the first load of the faster-whisper `base.en` model—including downloading the model weights and running the warm-up pass in the background start-up thread—takes approximately 56 s. Because warm-up runs asynchronously during application start-up (`lifespan` in `main.py`), subsequent requests do not pay this initialisation penalty. Once warmed, transcribing a short spoken answer takes approximately 0.6–0.7 s per answer on the CPU, which is fast enough for an interactive turn-based call.

### 5.4.3 Sample End-to-End Run and API Resilience

In a verified end-to-end run with a sample identity document, Gemini OCR extracted the document fields with a self-reported confidence of 0.98, YuNet cropped the portrait, face and voice comparisons matched above their respective thresholds ($\tau_{face}=0.20$, $\tau_{voice}=0.65$), all call questions were answered, and the decision engine produced an `approved` outcome with a trust score of approximately 92.8. During testing against the Gemini free tier, transient HTTP 503 (model overloaded) responses were observed and handled cleanly by `generate_with_fallback`, which fell back to `gemini-2.5-flash` or `gemini-flash-latest` without failing the user session.

### 5.4.4 Planned Biometric Error-Rate Evaluation

A systematic biometric evaluation has not yet been executed on public benchmark datasets; no error-rate numbers are claimed in this report. To validate and tune $\tau_{face}$ and $\tau_{voice}$ rigorously, the planned protocol evaluates:

- **Face verification** on the LFW [17] verification pairs using the exact YuNet + SFace pipeline (`face_service.py`), sweeping the cosine threshold to compute FAR, FRR, and EER in accordance with ISO/IEC 19795-1 [19].
- **Speaker verification** on LibriSpeech [18] (`test-clean`) genuine and impostor utterance pairs using the exact 80-band log-mel + ECAPA-TDNN ONNX pipeline (`voice_service.py`), sweeping the cosine threshold to compute FAR, FRR, and EER.

Table 5.3 provides the template for recording these metrics once the evaluation is executed.

**Table 5.3: Planned biometric error-rate evaluation on public datasets**

| Modality | Pipeline | Dataset | Current threshold | FAR at current threshold | FRR at current threshold | EER | Threshold at EER |
|---|---|---|---|---|---|---|---|
| Face verification | YuNet + SFace (128-d cosine) | LFW [17] | $0.20$ | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` |
| Speaker verification | ECAPA-TDNN ONNX (192-d cosine) | LibriSpeech [18] | $0.65$ | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` |
