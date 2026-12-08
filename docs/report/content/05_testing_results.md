# Chapter 5: Testing and Results

## 5.1 Test Plan

Testing covers four levels: (1) **Back-end unit and API tests** (`pytest` with FastAPI `TestClient` and SQLite, with `GEMINI_API_KEY` cleared and STT monkeypatched in priority tests); (2) **Front-end static checks** (`tsc -b && vite build` and `oxlint`); (3) **Manual E2E browser testing** across happy and error paths; and (4) **Planned biometric evaluation** on LFW [17] and LibriSpeech [18].

## 5.2 Test Cases

### 5.2.1 Automated Back-End Test Cases

Running `uv run pytest -q tests` in `backend/` passes all **41 test cases** across three test files (Table 5.1).

**Table 5.1: Automated back-end test suite summary (41 tests passing)**

| Group | Test file & cases | Count | What is verified | Status |
|---|---|---|---|---|
| Calibration knots | `test_decision.py` (`test_face_knots`, `test_voice_knots`, `test_document_and_call`) | 3 | Piecewise-linear clamping, 60-point pass knots ($0.30, 0.65$), doc portrait penalty ($-15$), call voice blend | Pass |
| Weight fusion | `test_decision.py` (`test_full_approved`, `test_weight_renormalization_liveness_optional`, `test_missing_liveness_caps_when_required`) | 3 | Full 5-vector approval ($\ge 75$), weight renormalisation ($0.30/0.90$), `LIVENESS_REQUIRED` cap | Pass |
| Hard rules & bands | `test_decision.py` (`test_expired_rejects`, `test_face_mismatch_rejects`, `test_liveness_fail_rejects`, `test_voice_mismatch_caps`, `test_low_call_caps`, `test_face_missing_caps_review`, `test_bands`, `test_all_missing_rejected`) | 8 | Reject overrides (expired, face, liveness), manual-review caps (voice, call $< 50$, missing step), band boundaries ($75/50$), empty session ($0$) | Pass |
| Number normalisation | `test_call.py` (`test_normalize` × 6) | 6 | Spoken years/digits (`"nineteen ninety eight"` → `"1998"`, `"two thousand three"` → `"2003"`, `"twenty twenty four"` → `"2024"`) | Pass |
| Deterministic grading | `test_call.py` (`test_grading_kinds`) | 1 | `year`, `last4`, `month`, `country` aliases/fuzzy match, `doctype` keywords, empty input | Pass |
| Call flow & audio | `test_call.py` (`test_full_flow`, `test_unanswered_counts_incorrect_and_restart`, `test_audio_path`, `test_errors`, `test_fallback_fields`) | 5 | `start`→`answer`→`complete`, 16 kHz WAV speaker check, HTTP 400/404/409 errors, 3-question fallback | Pass |
| Transcript priority & privacy | `test_call.py` (`test_typed_beats_audio_and_browser`, `test_server_transcript_beats_browser`, `test_empty_server_falls_back_to_browser` × 3, `test_nothing_at_all`, `test_no_leak_of_expected_or_heard`) | 7 | Priority `typed > server > browser`, unheard handling, zero leakage of secrets/utterances in responses or audit events | Pass |
| Session lifecycle & PII wipe | `test_sessions_api.py` (`test_finalize_flow_and_idempotency`, `test_finalize_empty_rejected`, `test_404`) | 3 | Idempotent `/finalize`, `transient_*` columns set to `NULL`, single `session_finalized` event, 404s | Pass |
| Admin API & UTC | `test_sessions_api.py` (`test_list_and_stats`, `test_admin_key_required_when_set`, `test_admin_open_when_key_unset`, `test_stats_extended_fields`, `test_timestamps_are_utc_aware_on_sqlite`) | 5 | Pagination/status filter, 401/200 `X-Admin-Key` gate, 7-day trend & averages, UTC-aware SQLite timestamps | Pass |

### 5.2.2 Manual End-to-End Test Cases

**Table 5.2: Manual end-to-end test scenarios**

| ID | Scenario | Expected behaviour | Outcome |
|---|---|---|---|
| E2E-01 | Happy-path 5-step flow | Trust score $\ge 75$, decision `approved`, transient PII wiped | Pass ($\approx 92.8$) |
| E2E-02 | Missing face in selfie | Server returns `"no face detected"`; retry allowed | Pass |
| E2E-03 | Voice clip $< 1$ s | Server rejects short clip; prompts re-recording | Pass |
| E2E-04 | Typed answer in AI call | Typed text bypasses STT and is graded deterministically | Pass |
| E2E-05 | Gemini 503 overload | `generate_with_fallback` retries fallback models transparently | Pass |
| E2E-06 | Admin KeyGate & finalised 409 | Wrong key returns 401; finalised session rejects edits with 409 | Pass |

## 5.3 Output Screenshots

Figures 5.1 to 5.11 are placeholders for the captured UI screens (`docs/report/screenshots/<name>.png`).

![Figure 5.1: Landing screen (`docs/report/screenshots/landing.png`)](../screenshots/landing.png)
![Figure 5.2: Document upload & OCR (`docs/report/screenshots/document.png`)](../screenshots/document.png)
![Figure 5.3: Live selfie capture (`docs/report/screenshots/selfie.png`)](../screenshots/selfie.png)
![Figure 5.4: Face verification result (`docs/report/screenshots/face_result.png`)](../screenshots/face_result.png)
![Figure 5.5: Voice enrolment & result (`docs/report/screenshots/voice.png`)](../screenshots/voice.png)
![Figure 5.6: AI verification call (`docs/report/screenshots/call.png`)](../screenshots/call.png)
![Figure 5.7: AI call summary (`docs/report/screenshots/call_summary.png`)](../screenshots/call_summary.png)
![Figure 5.8: Final decision (`docs/report/screenshots/decision.png`)](../screenshots/decision.png)
![Figure 5.9: Tech Inspector drawer (`docs/report/screenshots/inspector.png`)](../screenshots/inspector.png)
![Figure 5.10: Admin dashboard (`docs/report/screenshots/admin_dashboard.png`)](../screenshots/admin_dashboard.png)
![Figure 5.11: Session detail drawer (`docs/report/screenshots/session_drawer.png`)](../screenshots/session_drawer.png)

## 5.4 Performance Analysis

- **Automated verification:** All **41** back-end tests pass (`uv run pytest -q tests`); front-end `bun run build` (`tsc -b && vite build`) and `bun run lint` (`oxlint`) pass with **0 errors and 0 warnings**.
- **Speech transcription latency:** On the CPU-only development laptop (Intel Core i5-1035G4), first load and warm-up of faster-whisper `base.en` (including weight download) takes **≈56 s** in the background `lifespan` thread; subsequent transcription takes **≈0.6–0.7 s per answer**.
- **Sample E2E run & API resilience:** A verified end-to-end run achieved **OCR confidence 0.98** and an **approved** decision with a trust score of **≈92.8**. Free-tier Gemini HTTP 503 overloads were handled cleanly by `generate_with_fallback`.

### 5.4.1 Planned Biometric Error-Rate Evaluation

Threshold calibration on public datasets has not yet been executed. The planned protocol evaluates `face_service.py` on **LFW** [17] and `voice_service.py` on **LibriSpeech** (`test-clean`) [18] per ISO/IEC 19795-1 [19] (Table 5.3).

**Table 5.3: Planned biometric error-rate evaluation on public datasets**

| Modality | Pipeline | Dataset | Current threshold | FAR | FRR | EER | Threshold at EER |
|---|---|---|---|---|---|---|---|
| Face | YuNet + SFace (128-d) | LFW [17] | $0.30$ | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` |
| Speaker | ECAPA-TDNN (192-d) | LibriSpeech [18] | $0.65$ | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` | `[TO BE FILLED AFTER EVALUATION]` |
