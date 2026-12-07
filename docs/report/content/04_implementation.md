# Chapter 4: Implementation

## 4.1 Tools and Technologies

**Table 4.1: Tools and technologies (locked in `backend/uv.lock` and `frontend/package.json`)**

| Tool / Library | Version | Role |
|---|---|---|
| Python / `uv` / FastAPI / Uvicorn / Pydantic | 3.13 / 0.12 / 0.141.1 / 0.53.0 / 2.13.5 | Back-end runtime, HTTP API, schemas |
| SQLAlchemy / `psycopg` / SQLite | 2.0.54 / 3.3.9 / bundled | ORM, Neon PostgreSQL, local dev DB |
| OpenCV (`opencv-python`) / Pillow / NumPy | 5.0.0.93 / 12.3.0 / 2.5.3 | YuNet, SFace, image decoding |
| ONNX Runtime / `librosa` / SoundFile | 1.30.0 / 1.0.0 / 0.14.0 | ECAPA-TDNN inference, STFT, WAV I/O |
| `faster-whisper` / CTranslate2 | 1.2.1 / 4.9.2 | Server-side `base.en` int8 STT + VAD |
| `google-genai` / Gemini | 2.23.0 / `gemini-3.1-flash-lite` | Structured OCR, phrasing, free-text judge |
| YuNet / SFace / ECAPA-TDNN | 2023mar / 2021dec / VoxCeleb ONNX | ~230 KB / ~37 MB / ~80 MB (~117 MB total) |
| `pytest` | 9.2.0 | Automated back-end test suite |
| React / TypeScript / Vite / Tailwind / Bun | 19.2 / 6.0 / 8.3 / 4.3 / 1.4 | Front-end SPA, bundler, styling |
| `oxlint` / Motion / `lucide-react` | 1.83 / 15.0 / 1.47 | Linter, animations, icons |
| Docker / GitHub Actions / HF Spaces / Vercel / Neon | – | Container, CI, zero-cost hosting |

## 4.2 System Requirements

**Table 4.2: Hardware and software requirements**

| Component | Requirement |
|---|---|
| Development & Hosting | CPU-only (dev: Intel Core i5-1035G4, 8 GB RAM, Linux); HF Spaces CPU basic, Vercel, Neon free tier |
| Back-end software | Python 3.13+, `uv`, `libgl1`, `libglib2.0-0`, `libsndfile1`, Gemini API key, ONNX assets in `assets/` |
| Front-end & Applicant | Bun 1.x; modern browser (`getUserMedia`, `MediaRecorder`, `AudioContext`, `speechSynthesis`) over HTTPS/localhost |

## 4.3 Modules Description

- **Document Processing (`ocr_service.py`, `crop_service.py`):** Sends the image to Gemini with `ExtractedDocumentData` schema validation; YuNet (score $\ge 0.6$, NMS $0.3$) crops the highest-scoring face with 20% padding. Records field count (out of 5) and expiry status.
- **Face Verification (`face_service.py`):** Detects and aligns faces in both ID and selfie images via YuNet + SFace, comparing 128-d embeddings against `FACE_REC_THRESHOLD` (default `0.20`).
- **Voice Biometrics (`voice_service.py`):** Accepts two client-resampled 16 kHz mono WAV clips ($\ge 1$ s), extracts 192-d ECAPA-TDNN embeddings, compares via dot product against `VOICE_REC_THRESHOLD` (`0.65`), and stores the enrolment embedding transiently.
- **AI Verification Call (`call_service.py`, `stt_service.py`, `CallStep.tsx`):** Selects up to 3 challenges (`year`, `last4`, `country`, `month`, `doctype`), phrases them with Gemini (15 s timeout, template fallback), transcribes speech with `faster-whisper` `base.en` (priority: `typed > server > browser`), grades answers, and re-checks speaker similarity.
- **Decision Engine (`decision_service.py`):** Pure `evaluate(session)` function performing signal calibration, weighted fusion over completed vectors, band assignment, and stricter-only hard rules.
- **Session, Admin & UI (`session_service.py`, `admin/`, `components/ui/`):** Logs `AuditEvent` rows, wipes `transient_*` on `/finalize`, serves the `#/admin` dashboard (`KeyGate`, 7-day chart, signal quality, `SessionDrawer`), and provides the dark verification console with a *Tech Inspector* drawer.
- **Deployment & CI:** Non-root `python:3.13-slim` Dockerfile (port 7860, `/health`), Vercel SPA config with security headers, and GitHub Actions CI running `pytest`, `oxlint`, and `vite build`.

## 4.4 Algorithms Used

### 4.4.1 Cosine Similarity & Face Pipeline (YuNet + SFace)

Face (128-d) and speaker (192-d, L2-normalised) embeddings are compared via cosine similarity:

$$ s(\mathbf{a},\mathbf{b}) = \frac{\sum_{i=1}^{d} a_i b_i}{\sqrt{\sum_{i} a_i^2}\,\sqrt{\sum_{i} b_i^2}} \in [-1,1]. $$

YuNet detects the highest-score face and 5 landmarks; SFace aligns and extracts `e_id` and `e_selfie`, returning `match = s >= 0.20` (lower than SFace's 0.363 clean-benchmark threshold to tolerate aged/compressed ID photos, pending dataset calibration).

### 4.4.2 Audio Preparation, Log-Mel Features & ECAPA-TDNN

The browser resamples microphone audio via `OfflineAudioContext` to 16 kHz mono 16-bit PCM WAV (avoiding server-side FFmpeg). The server computes 80-band log-mel features ($N_{FFT}=400$, hop $160$, Hamming window, sentence mean normalisation):

$$ F_{m,t} = \ln\max\!\Big(\sum_{k=0}^{200} M_{m,k}\,|X_t(k)|^2,\; 10^{-10}\Big), \qquad \tilde F_{m,t} = F_{m,t} - \frac{1}{T}\sum_{t'=1}^{T} F_{m,t'} , $$

and feeds $\tilde F^\top \in \mathbb{R}^{T\times 80}$ to ECAPA-TDNN ONNX, L2-normalising the 192-d output (`match = s >= 0.65`).

### 4.4.3 Energy VAD, Whisper STT & Deterministic Grading

The browser VAD (`vad.ts`) computes RMS $r = \sqrt{\frac{1}{N}\sum x_n^2}$ over 2048-sample frames, accumulating speech time ($r>0.03$) and quiet time ($r<0.015$) with hysteresis, stopping at $T_s \ge 400$ ms and $T_q \ge 1500$ ms (or 15 s max; clips $< 32\,000$ PCM bytes are skipped). `stt_service.py` runs `base.en` (`beam_size=1`, `vad_filter=True`). `call_service.py` normalises spoken numbers (`"nineteen ninety eight"` $\to$ `"1998"`) and grades `year`, `last4`, and `month` strictly deterministically; only `country` and `doctype` allow a `<answer>`-fenced Gemini fallback judge. Call score is $q = 100 \cdot \text{correct}/\text{total}$.

### 4.4.4 Calibration, Weighted Fusion & Hard Rules

Face and voice similarities map to 0–100 via piecewise-linear knots $(x_0,0) \to (\tau,60) \to (x_2,100)$: face $(0.0, 0.20, 0.45)$ and voice $(0.30, 0.65, 0.85)$ (Figure 4.2):

$$ g(x)=\begin{cases} 0 & x\le x_0\\[2pt] 60\,\dfrac{x-x_0}{\tau-x_0} & x_0<x\le\tau\\[6pt] 60+40\,\dfrac{x-\tau}{x_2-\tau} & \tau<x\le x_2\\[6pt] 100 & x>x_2 . \end{cases} $$

![Figure 4.2: Piecewise-linear calibration of face and voice cosine similarity to a 0–100 score](figures/fig_calibration.png)

Document and call sub-scores are $s_{doc} = \mathrm{clamp}(100(0.6c + 0.4f/5) - 15p)$ and $s_{call} = 0.7q + 0.3g_{voice}(\bar v)$ (or $q$ if no call audio). Completed vectors $k \in P$ are fused with weights $w_{doc}=0.20$, $w_{face}=0.30$, $w_{voice}=0.20$, $w_{call}=0.20$, $w_{live}=0.10$, renormalised over $P$:

$$ S = \sum_{k\in P} \tilde w_k\, s_k, \qquad \tilde w_k = \frac{w_k}{\sum_{j\in P} w_j}. $$

Bands assign $S \ge 75$ (*approved*), $50 \le S < 75$ (*manual review*), $S < 50$ (*rejected*). Hard rules override to *rejected* on expired document, face non-match, or failed liveness, and cap at *manual review* on missing required step, voice non-match, or $q < 50$ (Figure 4.1). Gemini calls retry 429/500/503/504 across fallback models (`gemini_client.py`).

![Figure 4.1: Decision engine flow from signals to a decision](figures/fig_decision_flow.png)
