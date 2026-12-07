# Appendices

## Appendix A: User Manual

### A.1 Applicant Verification Flow

1. **Start:** Open the app over HTTPS or `localhost`, review the checklist, and click **Start Verification** (`POST /api/v1/sessions`).
2. **Step 1 (Document):** Upload a clear ID photo. Inspect the Gemini-extracted fields and YuNet portrait crop, then continue.
3. **Step 2 (Selfie):** Grant camera permission, align your face, and capture a selfie for YuNet + SFace comparison.
4. **Step 3 (Voice):** Grant microphone permission and record two $\ge 1$ s clips of the displayed phrase for ECAPA-TDNN comparison.
5. **Step 4 (AI Call):** Listen to the greeting and three questions; speak your answers (VAD stops after 1.5 s of silence or 15 s) or use the typed-answer fallback.
6. **Step 5 (Decision):** View the calibrated 0–100 trust score, outcome, reasons, and breakdown; optionally download the JSON report or open the **Tech Inspector**.

### A.2 Administrator Console

Navigate to `#/admin`, enter `X-Admin-Key` in **KeyGate** if configured, review the KPI tiles, 7-day decision chart, and signal-quality panel, and click any session row to inspect its breakdown and audit timeline.
