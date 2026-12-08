# Chapter 6: Conclusion and Future Work

## 6.1 Summary of the Project

OpenKYC demonstrates that a complete, multi-modal remote identity verification pipeline can be constructed using only open-source components and free-tier cloud services. The platform guides an applicant through five sequential steps—document upload, live selfie capture, voice enrolment and verification, a spoken AI verification call, and a final decision—backed by a stateless FastAPI service and a relational database. Document extraction uses Gemini with structured JSON output and automatic model fallback; portrait cropping and face comparison use YuNet and SFace on the CPU; speaker verification uses an ONNX-exported ECAPA-TDNN network; and spoken answers are transcribed locally on the server by faster-whisper (`base.en`) and graded deterministically for numeric challenges. A transparent decision engine normalises each signal to a 0–100 scale, fuses completed vectors with documented weights, and applies strict hard rules. Raw images and audio are never stored, and transient identity fields and voice embeddings are erased upon session finalisation.

## 6.2 Achievements Against Objectives

Table 6.1 maps each objective defined in Section 1.3 to the delivered artefact.

**Table 6.1: Achievements against project objectives**

| Objective | Summary of objective | Status and evidence |
|---|---|---|
| 1 | Template-free extraction of at least four ID fields plus country and expiry, and portrait cropping | Achieved (`ocr_service.py`, `crop_service.py`): extracts 6 fields + confidence via Gemini structured JSON; YuNet crops portrait with 20% padding. |
| 2 | CPU-based one-to-one face verification with configurable threshold | Achieved (`face_service.py`): YuNet + SFace 128-d cosine similarity with `FACE_REC_THRESHOLD` (default $0.30$). |
| 3 | Text-independent speaker verification and session-scoped enrolment embedding | Achieved (`voice_service.py`): 80-band log-mel + ECAPA-TDNN 192-d cosine similarity (`VOICE_REC_THRESHOLD=0.65`); embedding reused in call and wiped on finalisation. |
| 4 | Interactive 3-question AI call with server-side STT and injection-safe numeric grading | Achieved (`call_service.py`, `stt_service.py`): faster-whisper `base.en` on CPU; deterministic grading for year, month, and last-4; `<answer>`-fenced Gemini judge only for country/doctype. |
| 5 | Weighted 0–100 trust score fusion and stricter-only hard rules | Achieved (`decision_service.py`): piecewise-linear calibration, weights (0.20/0.30/0.20/0.20/0.10), bands (75/50), and hard-rule overrides. |
| 6 | Audit trail persistence, transient PII erasure, and zero raw media storage | Achieved (`db/models.py`, `sessions.py`): raw media processed in memory only; `transient_*` columns set to `NULL` on finalisation; `AuditEvent` logs non-identifying metadata. |
| 7 | Key-protected administrator dashboard with stats, 7-day trend, and audit view | Achieved (`frontend/src/admin/`): `#/admin` console gated by `X-Admin-Key` with KPI tiles, 7-day stacked chart, signal quality panel, and session drawer. |
| 8 | Automated test suite, zero-cost deployment, and reproducible FAR/FRR/EER protocol | Partially achieved: 41 back-end tests pass, front-end builds cleanly, and Docker/Vercel/Neon deployment is configured; dataset FAR/FRR/EER evaluation is defined but not yet executed. |

## 6.3 Limitations

An honest assessment of the delivered system highlights the following limitations:

1. **No liveness or anti-spoofing capture.** Although `decision_service.py` supports a `liveness` vector and `LIVENESS_REQUIRED`, the front end does not yet collect blink, head-turn, or passive presentation-attack signals. The system cannot detect printed photographs or replayed audio.
2. **No document authenticity verification.** The OCR module reads printed text; it does not validate holograms, microprint, MRZ check digits, cryptographic signatures, or Aadhaar QR codes, nor does it query external issuer databases.
3. **Unvalidated biometric thresholds.** The default thresholds ($\tau_{face}=0.30$, $\tau_{voice}=0.65$) and fusion weights were chosen on small development samples and have not yet been calibrated against LFW or LibriSpeech error-rate curves.
4. **Cloud dependency for document reading and free-text judging.** Sending document images to the Gemini API introduces a third-party network dependency, free-tier rate limits, and cross-border data transfer.
5. **English-only speech pipeline.** Both `base.en` Whisper weights and the question templates/number normaliser support English only.
6. **Abandoned sessions retain transient PII.** Because `transient_*` columns are wiped only when `/finalize` is called, an abandoned `in_progress` session keeps its transient columns until finalised or manually removed.
7. **Capability-based session access and free-tier cold starts.** Possession of the UUID4 `session_id` allows reading or finalising that session without per-applicant authentication, and free-tier container hosting sleeps when idle, causing cold-start delays.

## 6.4 Future Scope

The architecture is structured so that each limitation can be addressed incrementally:

1. **Liveness and presentation-attack detection.** Implement browser-side active challenges (e.g., randomised head-turn or blink prompts) or a lightweight passive anti-spoofing ONNX model, and set `LIVENESS_REQUIRED=true` in production.
2. **Dataset benchmarking and threshold calibration.** Execute the planned LFW and LibriSpeech evaluation to measure FAR, FRR, and EER, and tune $\tau_{face}$, $\tau_{voice}$, and the calibration knots accordingly.
3. **On-premises document extraction.** Replace the Gemini OCR call with a self-hosted vision-language model or a local layout-aware OCR pipeline (e.g., PaddleOCR / LayoutLM) to eliminate external API dependencies and keep document images local.
4. **Automated TTL purge for abandoned sessions.** Add a scheduled background task or database policy to wipe `transient_*` columns on `in_progress` sessions older than a configurable expiry window (e.g., 24 hours).
5. **Multilingual support and document security checks.** Switch Whisper to a multilingual model (e.g., `base`), localise question templates, and add MRZ check-digit and Aadhaar secure-QR verification where applicable.
6. **Production hardening.** Add per-IP rate limiting, short-lived signed session tokens instead of bare UUID capabilities, and application-level encryption for sensitive audit metadata.
