# Chapter 3: System Design

## 3.1 System Architecture

OpenKYC follows a three-tier architecture, shown in Figure 3.1. The presentation tier is a single-page application running in the applicant's or administrator's browser. The application tier is a stateless HTTP service that performs all verification computation. The data tier is a relational database that stores session records and the audit trail. The three tiers are deployed separately on free hosting services and communicate only through HTTPS.

![Figure 3.1: Three-tier architecture and deployment of OpenKYC](figures/fig_architecture.png)

**Presentation tier.** The front end is written in React 19 and TypeScript, bundled with Vite and styled with Tailwind CSS. It is served as static files from Vercel. It uses the browser's media APIs to capture the camera frame (`getUserMedia` and a canvas), to record microphone audio (`MediaRecorder`), to decode and resample audio to 16 kHz (`AudioContext` and `OfflineAudioContext`), to detect pauses in speech (an energy-based detector on an `AnalyserNode`) and to speak the agent's questions (`speechSynthesis`). All requests to the server go through a single helper module that prefixes the configured API base address; during development the Vite server proxies `/api` to the local back end.

**Application tier.** The back end is a FastAPI application written for Python 3.13. Routers under `api/v1` are deliberately thin: they validate input, call a service function and shape the response. Business logic lives in the `services` package (document reading, portrait cropping, face and voice biometrics, speech-to-text, call generation and grading, the decision engine, session helpers and the Gemini client). The ONNX model files for the face detector, face recogniser and speaker network are bundled in the container image, and models are loaded lazily on first use and cached in memory. The Whisper model is loaded in a background thread at start-up so that the first answer in a call does not pay the loading cost. The service runs in a Docker image on Hugging Face Spaces and listens on port 7860.

**Data tier.** SQLAlchemy 2 maps two tables, `verification_sessions` and `audit_events`. The connection URL is an environment variable: a local SQLite file for development and a pooled connection to Neon PostgreSQL in production, with no change to application code. The `postgres://` URL schemes issued by managed providers are rewritten to the explicit `postgresql+psycopg://` driver form.

**External service.** The only external dependency in the verification path is the Google Gemini API, which is called to read the document and to phrase the call questions. If the primary model is overloaded or rate-limited, the call is retried against fallback models.

The tiers interact in a fixed order for each applicant. The browser creates a session, then submits the document, the selfie and ID image, the two voice clips, the call answers and finally a finalise request; the server updates the session after each step and returns only the information the next screen needs.

## 3.2 UML Diagrams

### 3.2.1 Use Case Diagram

Figure 3.2 shows the actors and use cases. Two human actors interact with the system: the **Applicant** and the **Administrator**. The **Gemini API** appears as a secondary (external) actor.

![Figure 3.2: Use case diagram](figures/fig_usecase.png)

The applicant's use cases are: start a verification session; upload an identity document; capture a selfie and verify the face; record and verify voice samples; take the AI verification call (listen to a question, answer by voice or by typing); view the decision with its reasons; download the session report as JSON; and open the technical inspector. The «include» relationships are that the face step uses the portrait obtained from the document step and that the call uses identity fields extracted in the document step. The administrator's use cases are: enter the admin key; view aggregate statistics; browse and filter sessions; and open a session's detail and audit trail. The use cases "upload an identity document" and "take the AI verification call" both involve the Gemini API as a secondary actor.

### 3.2.2 Activity Diagram

Figure 3.3 gives the activity diagram of one verification session.

![Figure 3.3: Activity diagram of a verification session](figures/fig_activity.png)

The flow begins when the applicant presses *Start*, which creates a session. The applicant uploads a document; if reading fails, the applicant can retry with another image. Next the applicant captures a selfie; the system extracts embeddings from both faces and compares them. The applicant then records the enrolment phrase and repeats it; the system compares the clips and keeps the enrolment embedding. In the call, for each of three questions the agent speaks, the browser records the answer until a pause is detected or 15 seconds elapse, the server transcribes and grades it and compares the speaker with the enrolment embedding, and the next question follows. After the third answer the call is scored. Finalisation then runs the decision engine, stores the outcome, erases transient data and displays the decision. A decision node at the end distinguishes approved, manual review and rejected outcomes.

### 3.2.3 Sequence Diagrams

Two sequence diagrams are given. Figure 3.4 covers the document step, which is representative of the face and voice steps. Figure 3.5 covers one question of the AI call.

![Figure 3.4: Sequence diagram of the document upload step](figures/fig_sequence_document.png)

In the document sequence, the browser sends `POST /api/v1/documents/upload` with the image and the session identifier. The router checks that the content type is an image and that the session exists and is still open. The OCR service sends the image and an extraction instruction to Gemini with a JSON schema; the model's reply is validated into a typed object. The crop service runs YuNet on the image, selects the highest-confidence face, pads the box by 20 percent and returns a base64-encoded JPEG. The session service writes the non-identifying results to the session row, writes the identity fields into the transient column and appends a `document_processed` audit event. The response carries the fields and the portrait to the browser.

![Figure 3.5: Sequence diagram of one question in the AI verification call](figures/fig_sequence_call.png)

In the call sequence, the browser speaks the question with `speechSynthesis`, starts the recorder and the silence detector, and on silence converts the recording to a 16 kHz WAV file and posts it to `POST /api/v1/call/answer`. The server chooses the transcript (typed text first, otherwise Whisper output), grades it, computes the cosine similarity between the clip's speaker embedding and the stored enrolment embedding, stores the per-question result in the transient call state, appends a `call_answer` audit event that carries only the question identifier, correctness and similarity, and returns the result. The browser then advances to the next question.

## 3.3 Data Flow Diagrams

### 3.3.1 Level 0 (Context Diagram)

Figure 3.6 shows the system as a single process, **OpenKYC Verification System**, with three external entities. The *Applicant* supplies the document image, the selfie, voice recordings and spoken answers, and receives extracted fields, per-step results, call questions and the decision. The *Administrator* supplies the admin key and filter requests and receives statistics, session lists and session details. The *Gemini API* receives the document image and the phrasing and judging prompts, and returns structured JSON.

![Figure 3.6: Data flow diagram, Level 0](figures/fig_dfd0.png)

### 3.3.2 Level 1

Figure 3.7 decomposes the system into seven processes and two data stores.

![Figure 3.7: Data flow diagram, Level 1](figures/fig_dfd1.png)

| Process | Inputs | Outputs | Data stores touched |
|---|---|---|---|
| 1.0 Manage session | Start request, finalise request | Session identifier, final decision | D1 Sessions, D2 Audit |
| 2.0 Read document | ID image | Fields, portrait, document confidence | D1 (scores), D1 transient identity |
| 3.0 Verify face | ID image, selfie | Face similarity and match flag | D1 |
| 4.0 Verify voice | Enrolment clip, verification clip | Voice similarity, enrolment embedding | D1 (score), D1 transient embedding |
| 5.0 Conduct call | Spoken answers, typed answers | Per-answer correctness, call score | D1 transient call state, D1 call summary |
| 6.0 Decide | Session scores and flags | Trust score, decision, reasons, breakdown | D1, D2 |
| 7.0 Administer | Admin key, filters | Statistics, session list, session detail | D1, D2 (read only) |

Data store D1 is the `verification_sessions` table, including its transient columns; D2 is `audit_events`. The raw images and audio flow only between the browser and processes 2.0 to 5.0 and are not written to either store.

## 3.4 ER Diagram

Figure 3.8 shows the entity–relationship model. There are two entities. **VerificationSession** is the central entity, identified by a UUID, and **AuditEvent** records time-ordered events belonging to a session. The relationship is one-to-many: one session has zero or more audit events, and every audit event belongs to exactly one session. Deleting a session deletes its events (cascade).

![Figure 3.8: Entity–relationship diagram](figures/fig_er.png)

## 3.5 Database Design

### 3.5.1 Tables

The schema is defined in `backend/src/backend/db/models.py`. Table 3.1 lists the `verification_sessions` table and Table 3.2 the `audit_events` table. The type `UTCDateTime` is a custom SQLAlchemy type that stores timezone-aware UTC values on every backend; it was introduced because SQLite discards timezone information, which caused browsers to interpret returned timestamps as local time.

**Table 3.1: Table `verification_sessions`**

| Column | Type | Constraint | Description |
|---|---|---|---|
| id | VARCHAR(36) | Primary key; default UUID4 | Session identifier, used as an unguessable capability by the client |
| created_at | UTCDateTime | Default current UTC time | Creation time |
| updated_at | UTCDateTime | Default current time; updated on change | Last modification |
| status | VARCHAR(20) | Indexed; default `in_progress` | `in_progress`, `approved`, `manual_review` or `rejected` |
| document_type | VARCHAR(64) | Nullable | Document type reported by OCR (not identifying) |
| issuing_country | VARCHAR(64) | Nullable | Issuing country or code |
| document_confidence | FLOAT | Nullable | OCR self-reported confidence, 0 to 1 |
| document_fields_found | INTEGER | Nullable | Number of the five fields extracted |
| document_expired | BOOLEAN | Nullable | Whether the expiry date is in the past |
| portrait_found | BOOLEAN | Nullable | Whether a face was located on the document |
| face_similarity | FLOAT | Nullable | Raw SFace cosine similarity |
| face_match | BOOLEAN | Nullable | Similarity at or above the face threshold |
| liveness_score | FLOAT | Nullable | Liveness score, 0 to 100 (reserved; no producer yet) |
| liveness_passed | BOOLEAN | Nullable | Liveness outcome (reserved) |
| voice_similarity | FLOAT | Nullable | Raw ECAPA cosine similarity between enrolment and verification clips |
| voice_match | BOOLEAN | Nullable | Similarity at or above the voice threshold |
| call_score | FLOAT | Nullable | Percentage of call answers graded correct |
| call_voice_similarity | FLOAT | Nullable | Mean speaker similarity over the call answers |
| call_summary | JSON | Nullable | Questions with correctness; never the expected answers |
| final_score | FLOAT | Nullable | Fused trust score, 0 to 100 |
| decision | VARCHAR(20) | Nullable | `approved`, `manual_review` or `rejected` |
| decision_reasons | JSON (list) | Nullable | Human-readable reasons |
| score_breakdown | JSON | Nullable | Per-vector raw value, score, weights, contribution, thresholds and bands |
| finalized_at | UTCDateTime | Nullable | Time of finalisation |
| transient_identity | JSON | Nullable; **wiped at finalisation** | Name, date of birth, document number, expiry date, country, type |
| transient_voice_embedding | JSON (list of float) | Nullable; **wiped at finalisation** | 192-dimensional enrolment embedding |
| transient_call_state | JSON | Nullable; **wiped at finalisation** | Questions with expected answers and per-answer results |

**Table 3.2: Table `audit_events`**

| Column | Type | Constraint | Description |
|---|---|---|---|
| id | INTEGER | Primary key; auto-increment | Event number, also defines ordering |
| session_id | VARCHAR(36) | Foreign key to `verification_sessions.id`; `ON DELETE CASCADE`; indexed | Owning session |
| created_at | UTCDateTime | Default current UTC time | Event time |
| event_type | VARCHAR(48) | Not null | One of `session_created`, `document_processed`, `document_failed`, `face_verified`, `voice_verified`, `call_started`, `call_answer`, `call_completed`, `session_finalized` |
| detail | JSON | Nullable | Non-identifying details, such as scores and counts |

### 3.5.2 The transient-PII design

The step that generates the call questions needs the applicant's date of birth, document number and country, and the step that re-checks the speaker needs the enrolment embedding. These items are personal data, so they cannot simply be saved with the scores. The design therefore separates the table's columns into two groups. The first group, which is persisted permanently, contains only values from which a person cannot be identified: document type and country, confidence and counts, similarity scores, the decision and its reasons, and the audit events. The second group, the three `transient_*` columns, exists only while the session is `in_progress`. When the finalise endpoint runs, it computes and stores the decision and then sets all three columns to NULL in the same transaction (`wipe_transient_pii`). The endpoint is idempotent: a second call on a finalised session returns the stored result without re-evaluating, and every mutating endpoint rejects a finalised session with HTTP 409, so the wiped state cannot be repopulated. The public session view (`SessionDetail`) does not include the transient columns at all, so they cannot be returned even before finalisation.

A limitation of this design should be recorded. A session that is created but never finalised (for example, because the applicant closed the browser) keeps its transient columns indefinitely, because wiping is triggered only by finalisation. A time-based purge of abandoned sessions is listed as future work.

## 3.6 API Design

All business endpoints are mounted under `/api/v1`. Table 3.3 lists every endpoint. A response header `X-Process-Time-Ms`, added by middleware to every response, reports the server processing time. The interactive OpenAPI documentation is generated automatically at `/docs`.

**Table 3.3: REST API endpoints**

| Method | Path | Purpose | Authentication |
|---|---|---|---|
| GET | `/health` | Liveness probe used by the container health check and deployment checks | None |
| POST | `/api/v1/sessions` | Create a verification session; returns `session_id` (HTTP 201) | None |
| GET | `/api/v1/sessions` | List sessions, newest first, with `limit` (1–200), `offset` and `status` filter | `X-Admin-Key` when `ADMIN_API_KEY` is set |
| GET | `/api/v1/sessions/stats` | Totals by status, average trust score, last-seven-day decisions, average component scores | `X-Admin-Key` when `ADMIN_API_KEY` is set |
| GET | `/api/v1/sessions/{session_id}` | Session scores, decision, reasons, breakdown and audit events (no transient data) | None; the identifier is the capability |
| POST | `/api/v1/sessions/{session_id}/finalize` | Run the decision engine, persist the result, wipe transient data (idempotent) | None; the identifier is the capability |
| POST | `/api/v1/documents/upload` | Multipart image; returns OCR fields, base64 portrait and error text | None; optional `session_id` |
| POST | `/api/v1/face/verify` | Multipart `id_file` and `selfie_file`; returns match flag and similarity | None; optional `session_id` |
| POST | `/api/v1/voice/verify` | Multipart `enroll_file` and `verify_file` (WAV); returns match flag and similarity | None; optional `session_id` |
| POST | `/api/v1/call/start` | Build greeting and three questions from the transient identity; returns question texts only | None; `session_id` in body |
| POST | `/api/v1/call/answer` | Form with `session_id`, `question_id`, optional `audio`, `typed_answer`, `transcript`; returns correctness, speaker similarity and the transcript that was graded | None |
| POST | `/api/v1/call/complete` | Compute the call score and store the summary | None; `session_id` in body |

Errors follow the FastAPI convention of a JSON body with a `detail` string. The principal status codes are 400 (wrong content type, document step missing, too little data to form questions), 401 (admin key missing or wrong), 404 (unknown session or question), 409 (session already finalised or call not started) and 500 (unexpected failure).

The session identifier is a random version-4 UUID, which is unguessable but is a bearer-style capability rather than an authenticated identity: anyone who holds it can read or finalise that session. This is acceptable for a demonstration, and it is recorded as a limitation in Chapter 6.

## 3.7 Privacy and Security Design

Table 3.4 summarises the measures. Each corresponds to a design decision recorded in the project history and to one or more automated tests (Chapter 5).

**Table 3.4: Privacy and security measures**

| Concern | Measure |
|---|---|
| Data minimisation | Only scores, flags, document type and country, the decision and its reasons are permanent. Raw images and audio are decoded and processed in memory; the application never writes them to the database or to a file store. |
| Transient personal data | Identity fields, the enrolment embedding and the call state (with expected answers) are held in `transient_*` columns during the session and set to NULL on finalisation. |
| No leakage in responses | The call-start response contains only question texts and identifiers; answer responses never include expected values; the public session view excludes transient columns. The transcript that was graded is returned only to the speaker in the answer response and is not stored. |
| No leakage in logs | Transcripts and expected answers are never written to application logs or audit events. Audit details contain scores, counts and identifiers only. A test asserts that none of a set of secret strings appears in any response or audit event. |
| Untrusted speech | The applicant's speech is treated as untrusted input. Year, month and last-four-character challenges are graded by deterministic code only. Where an LLM judge is used (country and document type), the answer is wrapped in `<answer>` tags with angle brackets stripped and the text limited to 200 characters, and the prompt instructs the model to treat the content as data and to mark any embedded instruction as incorrect. |
| Question generation | The model that phrases the questions receives the question topics and the applicant's first name, never the expected values. If it fails, fixed templates are used. |
| Administrator access | Listing and statistics endpoints require the header `X-Admin-Key` when `ADMIN_API_KEY` is set. The comparison uses `secrets.compare_digest`. The dashboard keeps the key in the browser's session storage, which is cleared when the tab is closed. |
| Cross-origin policy | Allowed origins are an explicit list from `CORS_ORIGINS`, with no wildcard. Methods and headers are open for those origins, and the timing header is exposed. |
| Transport and browser policy | The deployed front end and back end are served over HTTPS (which browsers require for camera and microphone). The static site sends `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` and `Permissions-Policy` limiting camera and microphone to its own origin. |
| Secrets | The Gemini key and database URL are environment variables or hosting secrets and are excluded from version control. |
| Container | The image runs as an unprivileged user (uid 1000) and installs only locked dependencies. |

These measures reduce, but do not remove, privacy risk. The document image is sent to the Gemini API, which is a cross-border disclosure to a third party under that provider's terms; an applicant would have to be informed of this in a real deployment. The database is protected by the hosting provider's controls, and no application-level encryption of the audit trail is implemented.
