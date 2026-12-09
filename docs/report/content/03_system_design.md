# Chapter 3: System Design

## 3.1 System Architecture

OpenKYC uses a three-tier HTTPS architecture (Figure 3.1): a React 19 SPA presentation tier on Vercel, a stateless FastAPI application tier on Hugging Face Spaces (Docker, port 7860), and a SQLAlchemy 2 data tier (SQLite locally, Neon PostgreSQL in production).

![Figure 3.1: Three-tier architecture and deployment of OpenKYC](figures/fig_architecture.png)

- **Presentation tier:** Captures camera frames (`getUserMedia` + canvas), records microphone audio (`MediaRecorder`), resamples to 16 kHz mono WAV (`OfflineAudioContext`), runs energy-based VAD (`AnalyserNode`), and speaks questions (`speechSynthesis`). All API calls go through `lib/api.ts`.
- **Application tier:** Thin routers in `api/v1/` delegate to `services/`. ONNX models (YuNet, SFace, ECAPA-TDNN) are bundled and cached lazily; faster-whisper `base.en` warms up in a background start-up thread.
- **Data tier:** Maps `verification_sessions` and `audit_events`, rewriting `postgres://` URLs to `postgresql+psycopg://`.
- **External service:** Google Gemini API is used only for document OCR, question phrasing, and free-text judging, with automatic model fallback on 429/503.

## 3.2 UML Diagrams

### 3.2.1 Use Case Diagram

Figure 3.2 shows the **Applicant**, **Compliance Admin**, and secondary **Gemini API** actors.

![Figure 3.2: Use case diagram](figures/fig_usecase.png)

### 3.2.2 Activity Diagram

Figure 3.3 shows the five-step session lifecycle from session creation through finalisation and transient-PII erasure.

![Figure 3.3: Activity diagram of a verification session](figures/fig_activity.png)

### 3.2.3 Sequence Diagrams

Figures 3.4 and 3.5 detail the document upload step and one turn of the AI verification call.

![Figure 3.4: Sequence diagram of the document upload step](figures/fig_sequence_document.png)

![Figure 3.5: Sequence diagram of one question in the AI verification call](figures/fig_sequence_call.png)

## 3.3 Data Flow Diagrams

### 3.3.1 Level 0 (Context Diagram)

Figure 3.6 shows the system boundary with the Applicant, Compliance Admin, and Google Gemini API.

![Figure 3.6: Data flow diagram, Level 0](figures/fig_dfd0.png)

### 3.3.2 Level 1

Figure 3.7 decomposes the system into six processes and two data stores (`D1 verification_sessions`, `D2 audit_events`). Raw images and audio never reach either store.

![Figure 3.7: Data flow diagram, Level 1](figures/fig_dfd1.png)

| Process | Inputs | Outputs | Data stores touched |
|---|---|---|---|
| 1.0 Document processing | ID image | Fields, portrait, confidence | D1 (scores, transient identity), D2 |
| 2.0 Face verification | ID portrait, selfie | Face similarity, match flag | D1, D2 |
| 3.0 Voice verification | Enrolment & verify clips | Voice similarity, embedding | D1 (score, transient embedding), D2 |
| 4.0 AI call | Spoken/typed answers | Correctness, call score | D1 (transient call state, summary), D2 |
| 5.0 Decision engine | Session scores & flags | Trust score, decision, breakdown | D1, D2 |
| 6.0 Administration | Admin key, filters | Stats, session list & detail | D1, D2 (read only) |

## 3.4 ER Diagram

Figure 3.8 shows the one-to-many relationship between **VerificationSession** (UUID4 primary key) and **AuditEvent** (`ON DELETE CASCADE`).

![Figure 3.8: Entity–relationship diagram](figures/fig_er.png)

## 3.5 Database Design

### 3.5.1 Tables

Defined in `backend/src/backend/db/models.py` (Table 3.1 for the audit log and Table 3.2 for the session record). `UTCDateTime` enforces timezone-aware UTC storage across SQLite and PostgreSQL.

**Table 3.1: Schema of the `audit_events` table**

| Column | Type | Constraint | Description |
|---|---|---|---|
| `id` | INTEGER | PK; auto-increment | Event sequence ID |
| `session_id` | VARCHAR(36) | FK → `verification_sessions.id` (`CASCADE`), indexed | Owning session |
| `created_at` | UTCDateTime | Auto UTC | Event timestamp |
| `event_type` | VARCHAR(48) | Not null | `session_created`, `document_processed`, `document_failed`, `face_verified`, `voice_verified`, `call_started`, `call_answer`, `call_completed`, `session_finalized` |
| `detail` | JSON | Nullable | Non-identifying scores and counts only |

**Table 3.2: Schema of the `verification_sessions` table**

| Column | Type | Constraint / Lifecycle | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PK; UUID4 | Unguessable session capability ID |
| `created_at`, `updated_at` | UTCDateTime | Auto UTC | Creation and last update times |
| `status` | VARCHAR(20) | Indexed; default `in_progress` | `in_progress`, `approved`, `manual_review`, `rejected` |
| `document_type`, `issuing_country` | VARCHAR(64) | Nullable | Non-identifying document metadata |
| `document_confidence`, `document_fields_found` | FLOAT / INT | Nullable | OCR confidence (0–1) and field count (0–5) |
| `document_expired`, `portrait_found` | BOOLEAN | Nullable | Expiry and YuNet portrait flags |
| `face_similarity`, `face_match` | FLOAT / BOOL | Nullable | SFace cosine similarity and threshold flag |
| `liveness_score`, `liveness_passed` | FLOAT / BOOL | Nullable | Reserved for Phase 2 liveness |
| `voice_similarity`, `voice_match` | FLOAT / BOOL | Nullable | ECAPA cosine similarity and threshold flag |
| `call_score`, `call_voice_similarity` | FLOAT | Nullable | Call % score and mean speaker similarity |
| `call_summary` | JSON | Nullable | Questions and correctness (no expected answers) |
| `final_score`, `decision` | FLOAT / VARCHAR(20) | Nullable | Fused 0–100 score and final outcome |
| `decision_reasons`, `score_breakdown` | JSON | Nullable | Human-readable reasons and per-vector math |
| `finalized_at` | UTCDateTime | Nullable | Finalisation timestamp |
| `transient_identity` | JSON | **Wiped to NULL at finalize** | Name, DOB, doc number, expiry, country, type |
| `transient_voice_embedding` | JSON | **Wiped to NULL at finalize** | 192-d enrolment speaker embedding |
| `transient_call_state` | JSON | **Wiped to NULL at finalize** | Questions, expected answers, per-answer state |

### 3.5.2 The transient-PII design

`VerificationSession` separates permanent non-identifying scores from three `transient_*` columns needed only while `status == "in_progress"`. When `/finalize` runs, it persists the decision and sets all three `transient_*` columns to `NULL` in one commit. Subsequent mutations return HTTP 409, and `SessionDetail` omits transient columns. Abandoned `in_progress` sessions retain transient columns until finalised (TTL purge is future work).

## 3.6 API Design

All business routes live under `/api/v1` (Table 3.3); middleware adds `X-Process-Time-Ms`. Interactive docs are at `/docs`.

**Table 3.3: REST API endpoints**

| Method | Path | Purpose | Auth |
|---|---|---|---|
| GET | `/health` | Container liveness probe | None |
| POST | `/api/v1/sessions` | Create session (HTTP 201) | None |
| GET | `/api/v1/sessions` | Paginated session list with status filter | `X-Admin-Key` |
| GET | `/api/v1/sessions/stats` | Totals, 7-day trend, average component scores | `X-Admin-Key` |
| GET | `/api/v1/sessions/{id}` | Session scores, decision, breakdown, audit events | UUID capability |
| POST | `/api/v1/sessions/{id}/finalize` | Run decision engine, wipe transient PII (idempotent) | UUID capability |
| POST | `/api/v1/documents/upload` | Multipart ID image → OCR fields + base64 portrait | None |
| POST | `/api/v1/face/verify` | Multipart ID + selfie → face match & similarity | None |
| POST | `/api/v1/voice/verify` | Multipart enrolment + verify WAV → voice match & similarity | None |
| POST | `/api/v1/call/start` | Build greeting + 3 questions (texts only) | None |
| POST | `/api/v1/call/answer` | Grade spoken/typed answer + speaker re-check | None |
| POST | `/api/v1/call/complete` | Compute call score and store `call_summary` | None |

## 3.7 Privacy and Security Design

**Table 3.4: Privacy and security measures**

| Concern | Measure |
|---|---|
| Data minimisation | Raw images/audio processed in memory only; never persisted to disk or DB. |
| Transient PII | Identity fields, voice embedding, and call state wiped to `NULL` on `/finalize`. |
| No leakage | Transcripts and expected answers never logged, audited, or returned in `call/start` or `SessionDetail`. |
| Untrusted speech | Year, month, and last-4 graded deterministically; country/doctype LLM judge fenced in `<answer>` tags ($\le 200$ chars). |
| Admin & CORS | `X-Admin-Key` compared via `secrets.compare_digest`; explicit `CORS_ORIGINS`; HTTPS + security headers; non-root container (uid 1000). |
