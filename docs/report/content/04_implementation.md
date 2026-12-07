# Chapter 4: Implementation

## 4.1 Tools and Technologies

Table 4.1 lists the principal tools and libraries with the versions locked in the repository (`backend/uv.lock` for Python and `frontend/package.json` with the installed packages for JavaScript). Licences are those published by the respective projects to the best of the author's knowledge and should be re-checked before any redistribution.

**Table 4.1: Tools and technologies**

| Tool or library | Version | Licence | Role |
|---|---|---|---|
| Python | 3.13 | PSF | Back-end language |
| uv | 0.12 (build back end `uv_build` 0.12) | MIT / Apache-2.0 | Dependency and virtual-environment management |
| FastAPI [21] | 0.141.1 | MIT | HTTP API, request validation, OpenAPI documentation |
| Uvicorn | 0.53.0 | BSD-3-Clause | ASGI server |
| Pydantic | 2.13.5 | MIT | Typed request, response and OCR schemas |
| SQLAlchemy [23] | 2.0.54 | MIT | ORM and database abstraction |
| psycopg | 3.3.9 | LGPL-3.0 | PostgreSQL driver (Neon) |
| SQLite | bundled with Python | Public domain | Development database |
| OpenCV (`opencv-python`) [24] | 5.0.0.93 | Apache-2.0 | YuNet detector, SFace recogniser, image decoding |
| ONNX Runtime [25] | 1.30.0 | MIT | Inference of the ECAPA-TDNN model |
| librosa | 1.0.0 | ISC | STFT and resampling |
| SoundFile | 0.14.0 | BSD-3-Clause | WAV decoding |
| NumPy | 2.5.3 | BSD-3-Clause | Numerical arrays |
| Pillow | 12.3.0 | HPND | Image loading for the OCR call |
| faster-whisper [26] | 1.2.1 | MIT | Whisper inference with built-in VAD filter |
| CTranslate2 | 4.9.2 | MIT | Inference engine used by faster-whisper |
| google-genai [27] | 2.23.0 | Apache-2.0 | Gemini API client |
| Gemini `gemini-3.1-flash-lite` (primary) | API service | Proprietary, free tier | Document reading, question phrasing, answer judging |
| YuNet `face_detection_yunet_2023mar` [7], [28] | 2023 March release | MIT | Face detection and landmarks (about 230 KB) |
| SFace `face_recognition_sface_2021dec` [6], [28] | 2021 December release | Apache-2.0 | 128-d face embedding (about 39 MB) |
| ECAPA-TDNN ONNX (VoxCeleb) [10], [12] | Community ONNX export | Apache-2.0 as stated upstream | 192-d speaker embedding (about 83 MB) |
| Whisper `base.en` [13] | Model weights | MIT | English speech recognition |
| pytest | 9.2.0 | MIT | Automated tests |
| React [22] | 19.x | MIT | User-interface library |
| TypeScript | 6.0 | Apache-2.0 | Typed front-end code |
| Vite [29] | 8.3 | MIT | Development server and bundler |
| Tailwind CSS [30] | 4.3 | MIT | Utility-first styling and design tokens |
| Motion | 15.0 | MIT | Interface animation |
| lucide-react | 1.47 | ISC | Icons |
| Oxlint | 1.83 | MIT | Linter |
| Bun | 1.4 | MIT | Package manager and script runner |
| Docker | – | Apache-2.0 | Container image of the back end |
| GitHub Actions | – | Free plan | Continuous integration |
| Hugging Face Spaces [31] | – | Free tier | Back-end hosting |
| Vercel [32] | – | Free plan | Front-end hosting |
| Neon [33] | – | Free plan | Managed PostgreSQL |

## 4.2 System Requirements

### 4.2.1 Hardware

Table 4.2 gives the hardware used for development and the hardware required for deployment and for an applicant.

**Table 4.2: Hardware requirements**

| Role | Specification |
|---|---|
| Development machine | Laptop with an Intel Core i5-1035G4 processor (4 cores, 8 threads, 1.1 GHz base clock), about 8 GB of RAM, Linux, built-in webcam and microphone. No GPU is used. |
| Back-end deployment | Hugging Face Spaces "CPU basic" free hardware (a small number of shared vCPUs and several gigabytes of RAM; the provider's current limits should be checked). The container image holds about 117 MB of model files in addition to the Python environment. |
| Database | Neon free-tier PostgreSQL project. |
| Applicant device | Any laptop or phone with a camera, a microphone, speakers and a current browser (Chrome, Edge or Firefox) over a stable internet connection. |

### 4.2.2 Software

Table 4.3 lists the software requirements.

**Table 4.3: Software requirements**

| Role | Requirement |
|---|---|
| Back-end development | Python 3.13 or later; uv; system libraries `libgl1`, `libglib2.0-0` and `libsndfile1` for OpenCV and SoundFile (installed in the Docker image) |
| Front-end development | Bun 1.x (Node 20 or later is an alternative runtime) |
| Services | A Google AI Studio API key for Gemini (free tier) |
| Models | `face_detection_yunet_2023mar.onnx`, `face_recognition_sface.onnx`, `ecapa-speaker-v1.onnx` and `fbank-80x201-f32.bin` in `backend/src/backend/assets/`; the Whisper `base.en` weights are downloaded automatically on first use |
| Applicant | A browser that supports `getUserMedia`, `MediaRecorder`, `AudioContext` and `speechSynthesis`, and the camera and microphone permission on an HTTPS or localhost origin |
| Deployment | Docker, Git with Git LFS (the model files exceed the 10 MB limit of the hosting provider), accounts on Hugging Face, Vercel and Neon |

## 4.3 Modules Description

### 4.3.1 Document Processing

The module (`services/ocr_service.py`, `services/crop_service.py`, `api/v1/documents.py`) accepts an image and returns the extracted fields and a portrait. The OCR function opens the image with Pillow and sends it, together with a short instruction to act as a compliance engine and extract the document type, name, date of birth, document number, expiry date, issuing country and a confidence value, to the configured Gemini model. The request asks for a JSON response constrained by a Pydantic schema (`ExtractedDocumentData`), so the reply is validated into a typed object rather than parsed from free text. Fields that the model cannot find are `null`. The module returns `None` on any failure, and the router converts this into an unsuccessful response with a message, which lets the applicant retry.

Portrait cropping runs the YuNet detector with a score threshold of 0.6 and a non-maximum-suppression threshold of 0.3. The face with the highest score is chosen, its box is enlarged by 20 percent on each side and clipped to the image, and the crop is encoded as JPEG and returned as base64 for display. The detector object is created once and reused, with its input size set per image. When a session identifier is supplied, the service computes the number of non-empty fields among five (name, date of birth, document number, expiry date, country), parses the expiry date in the formats `DD-MM-YYYY`, `DD/MM/YYYY` or `YYYY-MM-DD` to set an expiry flag, and stores the non-identifying values on the session row and the identity fields in the transient column.

### 4.3.2 Face Verification

`services/face_service.py` implements one-to-one verification. Each image is decoded with OpenCV, the best face is detected with the same YuNet instance, the face is aligned to a canonical pose using the five landmarks, and SFace produces a 128-dimensional embedding. The two embeddings are compared with SFace's own `match` function in cosine mode, and the result is compared with the configured threshold (`FACE_REC_THRESHOLD`, default 0.20). The response contains a match flag, the similarity and an error text that is non-null when no face was found in either image or an embedding could not be produced. The front end sends the ID image held in memory from the document step and the selfie captured from the live video through a canvas as a JPEG; the selfie preview is mirrored to match the live view.

### 4.3.3 Voice Biometrics

`services/voice_service.py` implements the speaker verification described in Section 4.4.4. The applicant records the same phrase twice in the browser, and the two clips are converted on the client to 16 kHz mono WAV and posted together. The server decodes each clip, rejects clips shorter than one second, computes the embedding and returns the cosine similarity. The enrolment embedding is stored in the transient column for reuse during the call. The module also provides a function that compares a new clip with a stored embedding, which the call module uses for each answer.

### 4.3.4 AI Verification Call

The call module has four parts: question construction, transcription, grading and speaker re-check.

*Question construction* (`services/call_service.py`). From the transient identity the service builds up to three challenges, chosen in a fixed priority order from: year of birth, last four characters of the document number, issuing country, month of birth and document type. The expected value of each is computed in code. A Gemini call is then asked only to phrase the question topics conversationally and to write a one-sentence greeting using the applicant's first name; it never receives the expected values. If the call fails, times out after 15 seconds, or returns a different number of questions than requested, fixed template questions are used. The expected answers are stored only in the transient call state, and the response to the browser contains only the question text.

*Transcription* (`services/stt_service.py`). Answers are transcribed on the server by faster-whisper with the `base.en` model on the CPU at int8 precision, greedy decoding (beam size 1), English forced, the built-in voice-activity filter enabled, and a short initial prompt that biases decoding towards years, digits, month names, country names and document types. A background thread loads the model at start-up and runs one dummy pass so that kernels are compiled before the first applicant answer. The transcript used for grading is chosen in a fixed order: a typed answer, otherwise the Whisper transcript, otherwise a browser-supplied transcript. The browser no longer produces one, because browser speech recognition was removed after it proved unreliable and, in Chrome, sends audio to a third party; the parameter is retained for compatibility and tests.

*Grading.* Described in Section 4.4.7.

*Speaker re-check.* If an enrolment embedding is available and the answer contains audio, the clip's embedding is compared with it. The similarity is stored for the answer and averaged at the end of the call.

*Front-end behaviour* (`steps/CallStep.tsx`, `lib/vad.ts`, `lib/speech.ts`). The agent speaks the greeting and the first question with `speechSynthesis`. A `MediaRecorder` then records the microphone, and an energy-based detector (Section 4.4.5) ends the answer after a pause, or a 15-second limit ends it, whichever comes first. The recording is converted to a 16 kHz WAV file and uploaded. An orb animation shows whether the agent is speaking, listening or processing; a level meter shows the microphone input; the applicant can type an answer or skip a question. After the last question the call is completed, and a summary card shows the number of correct answers, the average speaker similarity and each question's result.

### 4.3.5 Decision Engine

`services/decision_service.py` contains a pure function that takes a session and returns the final score, the decision, a list of reasons and a breakdown. It performs, in order, normalisation of each signal to a 0–100 score, a weighted combination over the steps that were completed, assignment to a band, and the application of hard rules (Sections 4.4.8 and 4.4.10). The breakdown records for every vector the raw value, the normalised score, the nominal and effective weight and the contribution, together with the thresholds, bands and required steps in force, so that a reviewer can reproduce the arithmetic. All thresholds that are meant to be tuned (`FACE_REC_THRESHOLD`, `VOICE_REC_THRESHOLD`, `LIVENESS_REQUIRED`) are read from environment settings; the weights and bands are constants in the module.

### 4.3.6 Session and Audit

`services/session_service.py` and `db/models.py` implement session creation, retrieval, update helpers and the audit log. Every step writes one event with a small JSON detail (for example, the similarity and match flag for the face step). Creating a session is triggered only when the applicant presses *Start*, not when the page loads, which prevents empty sessions from accumulating. The `finalize` endpoint calls the decision engine, writes the result, wipes the transient columns, records `finalized_at` and logs `session_finalized`, all in one commit. The list and statistics endpoints support the dashboard with pagination, a status filter, counts by status, a seven-day decision series and component averages.

### 4.3.7 Admin Dashboard

The dashboard is reached through the hash route `#/admin` of the same single-page application. If the server answers 401 the interface shows a key-entry form, and the key is then sent as `X-Admin-Key` and kept in session storage. The dashboard shows tiles for total sessions, approved, manual-review, rejected and in-progress counts and the average trust score; a seven-day stacked decision chart; a signal-quality panel showing the average face similarity, voice similarity, call score and OCR confidence with the thresholds marked; and a paginated session table with a status filter. Selecting a row opens a drawer with the session's scores, decision reasons and audit events.

### 4.3.8 Front-End Experience and Design System

The interface was designed as a restrained, dark "secure verification console". Design tokens (colours, surfaces, text tones, accent and status colours) are declared once in the Tailwind theme, and reusable primitives (`Button`, `Card`, `Badge`, `Alert`, `ProgressBar`, `Spinner`, `StatTile`, `SectionTitle`) live in `components/ui`. An application shell provides a header, a sidebar with the five steps and their state, a compact progress bar on small screens, and a live session panel. A landing screen explains what the applicant needs (an identity document, a camera, a microphone and a quiet place). The *Tech Inspector* drawer has three tabs: the session's scores and decision, the audit trail, and system information; it can copy the session JSON. Animations respect the user's reduced-motion preference. The result screen presents the decision, a score dial, the per-vector breakdown, the reasons and a button to download the report as JSON.

### 4.3.9 Deployment and Continuous Integration

The back end is built from a Dockerfile based on `python:3.13-slim`. It installs the three system libraries, copies in `uv`, creates the unprivileged user required by Hugging Face Spaces, installs locked dependencies in a cached layer, then installs the project, and starts Uvicorn on port 7860. A container health check calls `/health`. The front end is deployed on Vercel with a configuration file that sets the build command, the output directory, a rewrite to `index.html` for single-page routing, and security headers; the API address is injected at build time through `VITE_API_BASE_URL`. A GitHub Actions workflow runs on every push and pull request: the back-end job installs system libraries and locked dependencies and runs `pytest`; the front-end job installs from the frozen lock file, runs the linter and builds. The `DEPLOY.md` document records the manual steps, including Git LFS for the model files and the CORS setting that links the two hosts.

## 4.4 Algorithms Used

### 4.4.1 Cosine similarity

Face and voice comparisons use cosine similarity of embedding vectors. For vectors $\mathbf{a},\mathbf{b}\in\mathbb{R}^d$,

$$ s(\mathbf{a},\mathbf{b}) = \frac{\sum_{i=1}^{d} a_i b_i}{\sqrt{\sum_{i} a_i^2}\,\sqrt{\sum_{i} b_i^2}} \in [-1,1]. $$

The speaker embedding is L2-normalised after extraction, so the similarity reduces to a dot product. The value is a score, not a probability, and is not a percentage.

### 4.4.2 Face pipeline: YuNet and SFace

```text
Algorithm FACE_VERIFY(I_id, I_selfie)
  for I in (I_id, I_selfie):
      faces <- YuNet.detect(I)                # box, 5 landmarks, score
      if faces is empty: return error
      f <- face with maximum score
      A <- SFace.alignCrop(I, f)              # align using the landmarks
      e_I <- SFace.feature(A)                 # 128-d embedding
  s <- cosine(e_id, e_selfie)
  return (match = s >= tau_face, similarity = s)
```

The detector is created with a score threshold of 0.6 and an NMS threshold of 0.3. The default decision threshold is $\tau_{face}=0.20$. This is lower than the value of 0.363 published for the SFace model on clean benchmark pairs. The lower value was adopted during development after a genuine pair (an identity card photograph and a passport photograph of the same person) scored about 0.22, below 0.363, while an impostor pair scored about $-0.01$ (project decision log, Decision 013). The choice was made from two pairs and is therefore weakly supported; it is the main reason that the planned error-rate evaluation (Section 5.4.4) is needed, and it is exposed as a configuration value so that it can be revised.

```python
# backend/src/backend/services/face_service.py
sim = get_recognizer().match(id_emb, selfie_emb)
response.match = sim >= settings.FACE_REC_THRESHOLD
response.similarity = float(sim)
```

### 4.4.3 Audio preparation (16 kHz mono WAV)

The speaker model and the Whisper model both expect 16 kHz mono audio. The browser records in a compressed container (typically WebM with Opus), so the client decodes the recording with `AudioContext.decodeAudioData`, renders it through an `OfflineAudioContext` created at 16 000 Hz with one channel (which performs the resampling and down-mixing), and writes the samples as 16-bit PCM with a 44-byte RIFF/WAVE header. Sending a WAV file removes the need for a transcoder such as FFmpeg on the server. The server decodes the file with SoundFile, averages channels if there are several, resamples with librosa if the rate differs, and rejects clips shorter than one second.

### 4.4.4 Log-mel features and ECAPA-TDNN embedding

The speaker network takes an 80-band log-mel filterbank sequence. The values in the code (`voice_service.py`) are: sample rate 16 000 Hz; FFT size 400 samples (25 ms); window length 400 with a Hamming window; hop 160 samples (10 ms); no centre padding; 80 mel bands taken from a precomputed $80\times201$ filterbank matrix shipped with the model. Let $|X_t(k)|^2$ be the power spectrum of frame $t$ at bin $k=0,\dots,200$, and $M$ the filterbank matrix. The features are

$$ F_{m,t} = \ln\max\!\Big(\sum_{k=0}^{200} M_{m,k}\,|X_t(k)|^2,\; 10^{-10}\Big), \qquad \tilde F_{m,t} = F_{m,t} - \frac{1}{T}\sum_{t'=1}^{T} F_{m,t'} , $$

where the second expression subtracts the mean over time for each band (sentence-level mean normalisation). The matrix $\tilde F^\top\in\mathbb{R}^{T\times 80}$ is fed to the ECAPA-TDNN ONNX model together with a relative length of 1.0, and the model returns a 192-dimensional vector $\mathbf{e}$. The vector is normalised, $\hat{\mathbf e}=\mathbf e/\lVert\mathbf e\rVert$ (a near-zero norm is treated as failure). Two clips are compared by $s=\hat{\mathbf e}_1\cdot\hat{\mathbf e}_2$ and accepted if $s\ge\tau_{voice}$, with default $\tau_{voice}=0.65$.

```python
# backend/src/backend/services/voice_service.py
stft = librosa.stft(wav, n_fft=N_FFT, hop_length=HOP, win_length=WIN,
                    window="hamming", center=False)
power = np.abs(stft) ** 2                          # (201, T)
mel = get_fbank_matrix() @ power                   # (80, T)
log_mel = np.log(np.maximum(mel, 1e-10))
log_mel = log_mel - log_mel.mean(axis=1, keepdims=True)
return log_mel.T.astype(np.float32)                # (T, 80)
```

The default of 0.65 is a working value chosen on real microphone recordings during development; like the face threshold, it has not yet been validated on a labelled corpus.

### 4.4.5 Energy-based voice activity detection

The browser decides when an answer has finished with a small detector (`frontend/src/lib/vad.ts`) rather than a button press. It attaches an `AnalyserNode` with an FFT size of 2048 to the microphone stream and, on every animation frame, reads the time-domain samples and computes the root-mean-square (RMS) amplitude

$$ r = \sqrt{\frac{1}{N}\sum_{n=1}^{N} x_n^2}. $$

With $\Delta t$ the time since the previous frame, two accumulators are maintained: speech time $T_s$ increases by $\Delta t$ when $r>0.03$, and quiet time $T_q$ is reset to zero in that case; $T_q$ increases by $\Delta t$ when $r<0.015$; between the two thresholds neither changes. The answer is declared finished when $T_s\ge 400$ ms and $T_q\ge 1500$ ms. The two different thresholds introduce hysteresis, so that breath noise and brief dips inside a word do not end the answer, and the minimum speech time prevents a background click from starting the countdown. A level indicator of $\min(1, r/0.15)$ drives the microphone meter. Independently of the detector, the recording is stopped after 15 seconds. A recording shorter than about one second (the code requires at least $16\,000\times2$ bytes of 16-bit PCM) is not uploaded; the server then receives no audio and no typed text, records the answer as unheard and grades it incorrect.

### 4.4.6 Speech transcription

The back end calls `WhisperModel.transcribe` with `language="en"`, `beam_size=1`, `vad_filter=True` and an initial prompt, and concatenates the segment texts. The VAD filter inside faster-whisper removes non-speech portions, which reduces the hallucinated text that Whisper can otherwise produce on silence. The model size is configurable (`tiny.en`, `base.en` or `small.en`) through `STT_MODEL_NAME`; `base.en` was chosen as the best compromise between latency and accuracy on the CPU.

### 4.4.7 Deterministic answer grading and number normalisation

Spoken numbers must be compared with digits from the document. The function `normalize_text` lower-cases the transcript, replaces hyphens, removes punctuation and scans the tokens; consecutive tokens that are number words (`zero`, `oh`, `one` to `nineteen`, the tens, `hundred`, `thousand`, `double`, `triple`) are collected into a run and converted into a digit string, while other tokens are copied unchanged. The word "o" is treated as a digit only inside an existing run. Conversion rules, in effect, are: a tens word followed by a unit word is added (`ninety eight` gives 98); a unit followed by `hundred` or `thousand` is multiplied (`two thousand three` gives 2003); `double` and `triple` repeat the following digit; and otherwise each number word contributes its digits in sequence, so that `one nine five six` gives 1956 and `nineteen ninety eight` gives 19 followed by 98, that is 1998. Examples from the test suite: "nineteen ninety eight" gives 1998, "twenty twenty four" gives 2024, and "it was Nineteen-Ninety-Eight!" gives "it was 1998".

The grader then applies a rule for each challenge kind to the normalised text $\hat t$ and the expected value $x$:

| Kind | Rule |
|---|---|
| year | $x$ appears as a whole number token in $\hat t$, or as a substring of the digits concatenated from $\hat t$ |
| last4 | $x$ (lower-case alphanumerics) is a substring of the alphanumerics of $\hat t$ |
| month | the month name, its three-letter abbreviation, or its number (with or without a leading zero) is a token of $\hat t$ |
| country | $\hat t$ contains the canonical name or an alias (for example "bharat", "ind" and "republic of india" for India) as a whole phrase, or a span of up to four words has a similarity ratio of at least 0.8 with the canonical name |
| doctype | a token falls in the keyword group of the expected type, or is a close match (ratio of at least 0.8, for tokens longer than three letters) to a group member |

The similarity ratio is that of Python's `difflib.SequenceMatcher`. Because these rules test containment rather than equality, an answer that contains the expected value among other words is accepted; this is intended, since people answer in sentences, but it also means that reading out a long string of digits could satisfy a year or last-four challenge. For country and document type only, a second stage is allowed when the deterministic rule fails and the transcript is non-empty: a Gemini judge decides whether the answer conveys the expected value, with the injection defences of Section 3.7. Year, month and last-four challenges are never passed to a language model.

```python
# backend/src/backend/services/call_service.py
def grade_answer(kind, question, expected, transcript) -> bool:
    if grade_deterministic(kind, expected, transcript):
        return True
    if kind in LLM_JUDGED_KINDS and transcript.strip():   # {"country", "doctype"}
        return grade_with_gemini(question, expected, transcript)
    return False
```

The call score is $q = 100\cdot\frac{\text{correct}}{\text{total}}$, where unanswered questions count as incorrect.

### 4.4.8 Calibration of raw signals to a common scale

Raw cosine similarities are not percentages, and the face and voice models have different useful ranges. Each is therefore mapped to a 0–100 score by a piecewise-linear function through three knots: a low value that maps to 0, the model's own decision threshold that maps to 60, and a high value that maps to 100. Between the knots the function is linear, and outside them it is clamped. For a similarity $x$ with knots $(x_0,0)$, $(\tau,60)$ and $(x_2,100)$,

$$ g(x)=\begin{cases} 0 & x\le x_0\\[2pt] 60\,\dfrac{x-x_0}{\tau-x_0} & x_0<x\le\tau\\[6pt] 60+40\,\dfrac{x-\tau}{x_2-\tau} & \tau<x\le x_2\\[6pt] 100 & x>x_2 . \end{cases} $$

The constants are $x_0=0.0$, $\tau=\tau_{face}=0.20$, $x_2=0.45$ for the face, and $x_0=0.30$, $\tau=\tau_{voice}=0.65$, $x_2=0.85$ for the voice (Figure 4.2). A similarity exactly at the threshold therefore scores 60, which is "just passing". The thresholds are read from configuration, so changing a threshold moves the middle knot with it.

![Figure 4.2: Piecewise-linear calibration of face and voice cosine similarity to a 0–100 score](figures/fig_calibration.png)

```python
# backend/src/backend/services/decision_service.py
def piecewise_linear(x, knots):
    if x <= knots[0][0]:
        return knots[0][1]
    for (x0, y0), (x1, y1) in zip(knots, knots[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return knots[-1][1]
```

The other two sub-scores are computed as follows. With OCR confidence $c\in[0,1]$, $f$ the number of fields found out of five, and $p=1$ if no portrait was found and 0 otherwise,

$$ s_{doc} = \mathrm{clamp}\big(100\,(0.6\,c + 0.4\,f/5) - 15\,p\big), \qquad s_{call}=\begin{cases}0.7\,q + 0.3\,g_{voice}(\bar v) & \bar v\text{ available}\\ q & \text{otherwise,}\end{cases} $$

where $\bar v$ is the mean speaker similarity over the call and $\mathrm{clamp}$ limits the value to $[0,100]$. The liveness score, if present, is used directly.

### 4.4.9 Gemini model fallback

The free Gemini tier regularly answers HTTP 503 (overloaded) or 429 (quota exceeded). The shared client function (`services/gemini_client.py`) builds an ordered list consisting of the primary model followed by the configured fallbacks (default `gemini-2.5-flash` and `gemini-flash-latest`) and tries each in turn. Only the status codes 429, 500, 503 and 504 are treated as retryable; any other API error is raised immediately, so a malformed request is not retried on several models. If every model fails, the last exception is raised and the callers fall back to their own behaviour (an unsuccessful OCR response, or template questions).

```python
# backend/src/backend/services/gemini_client.py
models = [primary_model] + [m for m in settings.GEMINI_FALLBACK_MODELS if m != primary_model]
for model in models:
    try:
        return get_client().models.generate_content(model=model, contents=contents, config=config)
    except errors.APIError as e:
        last_exc = e
        if getattr(e, "code", None) not in _RETRYABLE:
            raise
```

### 4.4.10 Weighted fusion and hard rules

Let $P$ be the set of vectors that were completed (document, face, liveness, voice, call), $s_k$ the 0–100 score of vector $k\in P$ and $w_k$ its nominal weight, with $w_{doc}=0.20$, $w_{face}=0.30$, $w_{voice}=0.20$, $w_{call}=0.20$ and $w_{live}=0.10$. Steps that were not completed are dropped, and the remaining weights are renormalised so that they sum to one. The trust score is

$$ S = \sum_{k\in P} \tilde w_k\, s_k, \qquad \tilde w_k = \frac{w_k}{\sum_{j\in P} w_j}. $$

The score is rounded to two decimals and assigned a band: $S\ge 75$ gives *approved*, $50\le S<75$ gives *manual review*, and $S<50$ gives *rejected*. Face carries the largest weight because it is the strongest link between the person and the document; liveness has a small weight because its main influence is through a hard rule. Hard rules are then applied and can only make the result stricter:

| Condition | Effect |
|---|---|
| Document expiry date in the past | Reject |
| Face comparison produced a non-match | Reject |
| Liveness check failed | Reject |
| A required step is missing (document, face, voice and call; also liveness if `LIVENESS_REQUIRED` is true) | Cap at manual review |
| Voice comparison produced a non-match | Cap at manual review |
| Call score below 50 | Cap at manual review |
| No step completed | Reject, score 0 |

The decision flow is summarised in Figure 4.1.

![Figure 4.1: Decision engine flow from signals to a decision](figures/fig_decision_flow.png)

```text
Algorithm DECIDE(session)
  for each vector k completed: s_k <- normalise_k(raw_k)
  S <- sum(w_k * s_k) / sum(w_k)             # weights renormalised over completed vectors
  d <- band(S)                               # approved >= 75, review >= 50, else rejected
  if expired or face_non_match or liveness_failed: d <- rejected
  else if required_step_missing or voice_non_match or call_score < 50:
       d <- min(d, manual_review)
  return (S, d, reasons, breakdown)
```

As an illustration (the figures are those of the "good" fixture in the unit tests and are not experimental results), consider OCR confidence 0.95 with five fields and a portrait, face similarity 0.50, liveness 90, voice similarity 0.80 and call score 90 without a call speaker similarity. The sub-scores are $s_{doc}=100(0.57+0.40)=97$, $s_{face}=100$ (since $0.50>0.45$), $s_{live}=90$, $s_{voice}=60+40\cdot\frac{0.15}{0.20}=90$ and $s_{call}=90$. The trust score is $0.20\cdot97+0.30\cdot100+0.10\cdot90+0.20\cdot90+0.20\cdot90=94.4$, which is in the approved band, and no hard rule applies. If the liveness step is absent and not required, the remaining weights sum to 0.90 and the score becomes $85.4/0.90\approx 94.9$.

The weights, the 60-point pass mapping and the bands are design choices made by the author, informed by the relative strength of the evidence, and have not been optimised against labelled data. They are documented and exposed in the breakdown precisely so that they can be criticised and tuned.
