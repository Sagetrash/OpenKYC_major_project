# OpenKYC: A Multi-Modal Biometric Identity Verification Platform with an AI-Driven Verification Call

ABSTRACT: Financial institutions must confirm that a remote applicant is the person named on a government identity document. Manual video verification is slow and costly, and commercial automated services are priced beyond the reach of small organisations and students. We present OpenKYC, a web-based platform that automates the main steps of remote identity verification using only free-tier and open-source components. A React application guides the applicant through document upload, selfie capture, voice enrolment, a short spoken question-and-answer call, and a final decision. A FastAPI back end extracts identity fields from the document with the Gemini multimodal model, compares faces with the YuNet and SFace networks, verifies the speaker with an ECAPA-TDNN embedding, transcribes spoken answers with a locally hosted Whisper model, and grades them deterministically. A decision engine converts each cosine similarity into a calibrated score, fuses the scores with fixed weights, and applies hard rules to produce an approve, review or reject outcome. Identity fields and voice embeddings are held only transiently and erased when a session is finalised, and raw images and audio are never stored. The back end passes 41 automated tests, and a sample end-to-end verification completed with a trust score of about 92.8. Biometric error rates on public datasets have not been measured yet.

KEYWORDS: electronic KYC, speaker embeddings, score-level fusion, speech transcription, privacy by design, open-source computer vision, liveness

## I. INTRODUCTION

Digital onboarding requires financial institutions and online services to verify a remote applicant's identity without a branch visit. In India, the Reserve Bank of India Master Direction on Know Your Customer [1] defines several identification channels, including the Video-based Customer Identification Process (V-CIP), in which an official conducts a live audio-visual session, compares the applicant with their identity document, and records an auditable trail.

Manual V-CIP scales poorly because staff time grows linearly with the number of applicants, and most checks are routine: reading document fields, comparing faces, and asking knowledge questions. CPU-friendly neural networks for face detection [2], face recognition [3], speaker embeddings [4], speech recognition [5] and multimodal document understanding [6] can automate these checks. Commercial eKYC vendors offer hosted pipelines, but per-verification pricing, closed models and third-party data retention make them a poor fit for student research and small pilots, particularly under the data-minimisation principles of the Digital Personal Data Protection Act, 2023 [7]. OpenKYC is an open, explainable alternative that keeps personal data only for the length of a session, built on open-source and free-tier components. It is an educational prototype and is not certified for regulated onboarding.

Existing options leave five gaps for academic and small-scale use: the staff cost and limited hours of manual V-CIP; the per-call fees, undisclosed thresholds and third-party media retention of commercial services; the inability of a single modality to confirm both the person and knowledge of the document; the indefinite retention of raw images, audio and personal data in many prototypes; and the lack of documented weights or rules when noisy biometric signals are combined. This paper addresses these gaps with the following contributions.

1) A zero-cost, five-step verification pipeline that combines document reading, face matching, speaker verification and a spoken call, with every component either open source or on a free tier.

2) An AI verification call in which the challenges concern the applicant's document, speech is transcribed on the server with Whisper, numeric answers are graded deterministically, and the speaker is re-checked on every answer.

3) A decision engine that calibrates each signal with a piecewise-linear map, fuses the signals with documented weights, and applies hard rules that can only make the outcome stricter.

4) A transient-PII design in which identity fields, the voice embedding and call state are erased when a session is finalised, and raw media is never stored.

5) An implementation with 41 passing automated tests and a defined, but not yet executed, FAR/FRR/EER evaluation protocol.

## II. RELATED WORK

### A. Face detection and recognition

The cascade of boosted Haar-like features of Viola and Jones [8] reached real-time speed on the hardware of 2001 but is sensitive to pose, illumination and occlusion. Convolutional detectors later replaced hand-designed features. YuNet [2] is a compact convolutional detector that predicts the face box, five facial landmarks and a confidence score in one pass. It is distributed in ONNX form through the OpenCV model zoo [9] and exposed in OpenCV as FaceDetectorYN [10].

FaceNet [11] trained an embedding network with a triplet loss, and ArcFace [12] added an angular margin to the softmax loss so that embeddings of one identity cluster on a hypersphere and are compared by cosine similarity. SFace [3] uses a sigmoid-constrained hypersphere loss to tolerate label noise and provides a lightweight network, also in the OpenCV zoo [9], that produces a 128-dimensional embedding. Its documented cosine threshold under the authors' evaluation protocol is 0.363. Such thresholds depend on the dataset. Labeled Faces in the Wild (LFW) [13] contains mostly clean photographs, whereas an identity document carries a small, compressed, often scanned portrait that may be many years old. During this project we found that a threshold taken from a clean-image benchmark can be too strict for ID-versus-selfie matching (Section IV-B).

### B. Speaker verification

The i-vector approach of Dehak et al. [14] projects an utterance onto a low-dimensional total-variability space. X-vectors [15] replaced the generative front end with a time-delay neural network trained to classify speakers, and use a hidden layer as the embedding. ECAPA-TDNN [4] adds channel- and context-dependent attention, multi-scale residual blocks, multi-layer feature aggregation and attentive statistics pooling, and is a standard baseline on VoxCeleb [16]. Pretrained models are distributed by the SpeechBrain toolkit [17] and can be exported to ONNX.

### C. Speech recognition and document reading

Whisper [5] is an encoder-decoder transformer trained on a very large collection of weakly supervised audio-text pairs. The faster-whisper project [18] re-implements its inference on the CTranslate2 engine, which supports 8-bit integer quantisation on CPUs and includes a voice-activity filter. Running the model on the server makes transcription identical in every browser and keeps audio away from third-party recognisers.

Tesseract [19] recognises characters but returns a plain transcript, so an application still has to decide which string is the name or the document number. Layout-aware models such as LayoutLM [20] extract such key-value pairs after fine-tuning on annotated forms. Multimodal language models such as Gemini [6] accept an image and an instruction and can return output that follows a given schema without a separate OCR stage or layout-specific training, and they are available with a free usage tier [21]. The cost is a cloud dependency, non-deterministic output, and a confidence value that the model reports about itself. We adopt this approach for OCR and record the reported confidence as an input to the document score.

### D. Commercial eKYC and evaluation

Vendors such as Onfido, Jumio, IDfy and Persona offer hosted identity verification, generally combining capture SDKs, document classification and extraction, selfie comparison with liveness or presentation-attack detection, and case-management dashboards, sold per verification through an API. Their accuracy, pricing and features change over time and are not compared here. They differ from OpenKYC in being operated for production, possibly independently assessed, and equipped with dedicated anti-spoofing models. OpenKYC is open and zero-cost, and it lacks those capabilities.

Biometric verification is evaluated with the false acceptance rate (FAR), the false rejection rate (FRR) and the equal error rate (EER), the value at which the two coincide. ISO/IEC 19795-1 [22] defines these quantities and the reporting practice. Resistance to presentation attacks such as printed photographs or replayed audio is covered by a separate standard [23]. Our planned evaluation follows the first standard. Because liveness is not implemented, we make no claim under the second.

We chose, for each task, the smallest open model that runs acceptably on a CPU, and accepted a cloud dependency only where no comparable local option was available at zero cost. Document reading is the only such dependency. ArcFace-class models would probably be more accurate on difficult images, but the OpenCV SFace model needs no additional deep-learning framework, which keeps the container small and the cold start short.

## III. SYSTEM ARCHITECTURE

OpenKYC uses a three-tier HTTPS architecture (Fig. 1). The presentation tier is a React 19 single-page application [24] hosted on Vercel [25]. The application tier is a stateless FastAPI service [26] running in a Docker container on Hugging Face Spaces [27]. The data tier uses SQLAlchemy 2 [28] with SQLite in development and Neon PostgreSQL [29] in production.

The presentation tier captures camera frames with getUserMedia and a canvas, records microphone audio with MediaRecorder, resamples it to 16 kHz mono WAV with OfflineAudioContext, runs an energy-based voice-activity detector, and speaks the call questions with the browser's speech synthesis. The application tier exposes thin routers under `/api/v1` that delegate to service modules. The YuNet, SFace and ECAPA-TDNN models run through OpenCV and ONNX Runtime [10], [30], are bundled with the container, and are loaded lazily. The faster-whisper model warms up in a background thread at start-up.

The data tier holds two tables, `verification_sessions` and `audit_events`, in a one-to-many relation with cascading delete. Audit events store non-identifying scores and counts only. The Gemini API is the single external service. It is used for document OCR, question phrasing and free-text judging, and requests are retried across fallback models on HTTP 429, 500, 503 and 504.

Each session is identified by an unguessable UUID4 that acts as a capability. Administrator routes require an `X-Admin-Key` header, compared with a constant-time function. Cross-origin access is limited to configured origins, and the container runs as a non-root user.

## IV. METHODOLOGY

### A. Document reading

The document image is sent to Gemini with a schema that is validated on return. The schema covers the identity fields, issuing country, expiry date and a confidence value. YuNet then locates faces on the same image, using a score threshold of 0.6 and non-maximum suppression at 0.3, and crops the highest-scoring face with 20% padding as the ID portrait. The pipeline records how many of five fields were found and whether the document has expired.

FIG: ../report/figures/fig_architecture.png | Three-tier architecture and deployment of OpenKYC. | span

### B. Face verification

YuNet detects the highest-scoring face and its five landmarks in both the ID portrait and the live selfie. SFace aligns each face and extracts a 128-dimensional embedding. Two embeddings are compared by cosine similarity,

EQ: *s*(**a**, **b**) = (**a** · **b**) / (|**a**| |**b**|),

and the faces match when *s* ≥ 0.30. This threshold is lower than the 0.363 documented for SFace on clean benchmark images, to tolerate aged and compressed ID photographs. It is pending calibration on a dataset.

### C. Voice verification

The browser resamples microphone audio to 16 kHz mono 16-bit PCM WAV, which avoids a server-side FFmpeg dependency. The server computes 80-band log-mel features with an FFT size of 400, a hop of 160 samples and a Hamming window, followed by mean normalisation over time:

EQ: *F*_{*m*,*t*} = ln max( Σ_{*k*} *M*_{*m*,*k*} |*X*_{*t*}(*k*)|^{2}, 10^{-10} ) ## *F*′_{*m*,*t*} = *F*_{*m*,*t*} − (1/*T*) Σ_{*t*'} *F*_{*m*,*t*'}

An ONNX export of ECAPA-TDNN trained on VoxCeleb maps the features to a 192-dimensional embedding, which is L2-normalised. Enrolment and verification clips must each last at least one second, and the voices match when the cosine similarity is at least 0.65. The enrolment embedding is kept transiently and reused during the call.

### D. AI verification call

The call selects up to three challenges from five kinds: year, last four digits, issuing country, month and document type. Gemini phrases the questions, with a 15 s timeout and a template fallback. The browser detector computes the RMS energy *r* of 2048-sample frames and tracks speech time (*r* > 0.03) and quiet time (*r* < 0.015) with hysteresis. It stops the recording after at least 400 ms of speech followed by 1500 ms of quiet, or after 15 s, and skips clips shorter than 32,000 PCM bytes.

The server transcribes each answer with faster-whisper `base.en` (beam size 1, voice-activity filter on). The transcript source has a fixed priority: typed text, then the server transcript, then the browser transcript. A normaliser converts spoken numbers, for example "nineteen ninety eight" to "1998". Year, last-four and month answers are graded by deterministic rules. Only the country and document-type answers may fall back to a Gemini judge, and the transcript is fenced in `<answer>` tags and limited to 200 characters because speech is untrusted input. Each answer also triggers a speaker re-check against the enrolment embedding. The call score is

EQ: *q* = 100 · *correct* / *total*.

### E. Decision engine

Face and voice similarities are mapped to a 0 to 100 scale by a piecewise-linear function with knots (*x*_{0}, 0), (*τ*, 60) and (*x*_{2}, 100) (Fig. 2). The face knots are (0.0, 0.30, 0.45) and the voice knots are (0.30, 0.65, 0.85), so a similarity at the match threshold scores 60:

EQ-CASES: *g*(*x*) = 0, *x* ≤ *x*_{0} ## 60 (*x* − *x*_{0}) / (*τ* − *x*_{0}), *x*_{0} < *x* ≤ *τ* ## 60 + 40 (*x* − *τ*) / (*x*_{2} − *τ*), *τ* < *x* ≤ *x*_{2} ## 100, *x* > *x*_{2}.

FIG: ../report/figures/fig_calibration.png | Piecewise-linear calibration of face and voice cosine similarity to a 0 to 100 score. | col

The document and call sub-scores are

EQ: *s*_{doc} = clamp(100 (0.6 *c* + 0.4 *f* / 5) − 15 *p*) ## *s*_{call} = 0.7 *q* + 0.3 *g*_{voice}(*v*_{avg})

where *c* is the OCR confidence in [0, 1], *f* is the number of fields found, *p* is 1 when no portrait was found on the document and 0 otherwise, and *v*_{avg} is the mean speaker similarity during the call. If the call produced no audio, *s*_{call} equals *q*. The vectors that were completed form a set *P*. They are fused with the weights in Table I, renormalised over *P*:

EQ: *S* = Σ_{*k* in *P*} *w*′_{*k*} *s*_{*k*}, *w*′_{*k*} = *w*_{*k*} / Σ_{*j* in *P*} *w*_{*j*}.

TABLE: Decision engine parameters.
Parameter | Value
Fusion weights (document, face, voice, call, liveness) | 0.20, 0.30, 0.20, 0.20, 0.10
Approved | *S* ≥ 75
Manual review | 50 ≤ *S* < 75
Rejected | *S* < 50
Face match threshold | 0.30
Voice match threshold | 0.65
Reject on | expired document, face non-match, failed liveness
Cap at manual review on | missing required step, voice non-match, *q* < 50

The hard rules in Table I only make the outcome stricter and override the band. The engine is a pure function of the session record, so the same scores always give the same decision. It also stores human-readable reasons and a per-vector breakdown with the decision.

### F. Privacy and transient personal data

Raw images and audio are processed in memory and never written to disk or to the database. Identity fields, the voice embedding and the call state live in three transient columns of the session record. The finalisation endpoint saves the decision and sets all three columns to NULL in one commit. Later modifications of a finalised session return HTTP 409, and the session detail view omits the transient columns. Transcripts and expected answers are never logged, audited, or returned when the call starts. A session that is abandoned before finalisation keeps its transient columns until it is finalised, because an automatic purge has not been implemented.

## V. IMPLEMENTATION

The back end runs on Python 3.13 with FastAPI [26], SQLAlchemy 2.0.54 [28], OpenCV 5.0.0.93 [10], ONNX Runtime 1.30.0 [30] and faster-whisper 1.2.1 [18] on CTranslate2 4.9.2. The google-genai client 2.23.0 calls the `gemini-3.1-flash-lite` model [21]. The front end uses React 19.2, TypeScript 6.0, Vite 8.3 and Tailwind CSS 4.3, built with Bun. The YuNet (2023 March), SFace (2021 December) and ECAPA-TDNN models occupy about 230 KB, 37 MB and 80 MB, a total of about 117 MB.

The decision logic is a single module with a pure evaluation function, which makes the calibration, weights and rules testable without a server. Session handling writes an audit event for each step, wipes the transient columns at finalisation, and serves an administrator console behind the admin key. The console has summary tiles, a 7-day trend chart, a signal-quality panel and a session drawer that lists the audit events. The applicant console includes a Tech Inspector drawer.

The system is deployed as a non-root `python:3.13-slim` Docker image on Hugging Face Spaces [27] with a health-check endpoint, a static front end on Vercel [25] with security headers, and a Neon database [29]. GitHub Actions runs the test suite, the linter and the front-end build. All of these use free plans, and the free Gemini tier is rate limited [21]. The free back-end tier suspends idle instances, so the first request after a pause can take tens of seconds.

## VI. RESULTS AND DISCUSSION

### A. Automated and manual testing

The back-end suite runs with pytest, the FastAPI test client and SQLite, with the Gemini key cleared and speech recognition replaced by a stub in the priority tests. All 41 tests pass (Table II). The front end passes `tsc -b && vite build` and the oxlint linter with 0 errors and 0 warnings.

TABLE: Automated back-end tests (41 passing).
Group | Tests
Calibration knots, document penalty, call voice blend | 3
Weight fusion and renormalisation | 3
Hard rules and band boundaries | 8
Spoken-number normalisation | 6
Deterministic grading | 1
Call flow, audio path and error codes | 5
Transcript priority and no-leak checks | 7
Session lifecycle and PII wipe | 3
Administrator API and UTC timestamps | 5

Six manual end-to-end scenarios also passed. In the happy path the applicant completed all five steps, received an approved decision and the transient data was wiped. A selfie without a face returned a "no face detected" message and allowed a retry, and a voice clip under one second was rejected. A typed answer in the call bypassed speech recognition and was graded by the same rules. An HTTP 503 overload from the free Gemini tier was handled by the fallback models. A wrong administrator key returned 401, and edits to a finalised session returned 409.

### B. Sample end-to-end run

One complete run on a local deployment gave an OCR confidence of 0.98 and an approved decision with a trust score of about 92.8 (Fig. 3). This is a single functional run and says nothing about error rates.

FIG: ../report/screenshots/decision.png | Final decision screen of a sample verification run. | col

### C. Latency

On the development laptop (Intel Core i5-1035G4, 8 GB RAM, CPU only), the first load and warm-up of faster-whisper `base.en`, including the weight download, takes about 56 s in the background start-up thread. Later transcription takes about 0.6 to 0.7 s per answer. They come from one machine and were not measured in a controlled benchmark.

### D. Planned biometric evaluation

The FAR, FRR and EER of the face and voice pipelines have not been measured, and we report no accuracy figures. The planned protocol evaluates the YuNet and SFace pipeline on LFW [13] and the ECAPA-TDNN pipeline on LibriSpeech test-clean [31], following ISO/IEC 19795-1 [22]. For each modality the similarity threshold is swept to obtain FAR and FRR curves, the EER and the threshold at which it occurs, and these are compared with the current thresholds of 0.30 and 0.65.

The current thresholds, calibration knots and fusion weights were chosen on small development samples. Until the evaluation is run, the thresholds are working values that favour tolerance of aged ID photographs, and the decision score is an explainable heuristic that has not been calibrated as a probability.

## VII. LIMITATIONS AND FUTURE WORK

The system has the following limitations. It has no liveness or anti-spoofing capture: the decision engine supports a liveness vector and a `LIVENESS_REQUIRED` setting, but the front end collects no signal, so printed photographs and replayed audio cannot be detected, and we make no claim under ISO/IEC 30107-3 [23]. It does not verify document authenticity such as holograms, microprint, MRZ check digits, signatures or Aadhaar QR codes. Its thresholds and weights are unvalidated. Sending document images to Gemini adds a third-party dependency, free-tier rate limits and cross-border data transfer. The speech pipeline supports English only. Abandoned sessions retain transient personal data. Possession of a session UUID gives access to that session without per-applicant authentication, and the free hosting tier has cold starts.

Future work follows the same order. We plan to add browser-side active liveness challenges or a lightweight passive anti-spoofing model. We will run the LFW and LibriSpeech evaluation and tune the thresholds and calibration knots from the measured curves. We will replace the Gemini OCR call with a self-hosted vision-language model or a local layout-aware pipeline such as PaddleOCR or LayoutLM [20], add a scheduled purge of transient columns on stale sessions (for example after 24 hours), and extend the system with a multilingual speech model, MRZ check digits and Aadhaar secure-QR verification. Production use would also need per-IP rate limiting, short-lived signed session tokens and application-level encryption of sensitive audit metadata.

## VIII. CONCLUSION

OpenKYC combines document reading, face matching, speaker verification and a spoken call into one verification flow built from open-source and free-tier components. A decision engine with documented calibration, weights and hard rules turns the signals into an explainable score, and identity data and voice embeddings are erased when a session is finalised. The back end passes 41 automated tests and a sample end-to-end run was approved. Its biometric thresholds have not been validated and it has no liveness detection, so it is not suitable for regulated onboarding until the planned evaluation and the other items in Section VII are completed.

## REFERENCES

[1] Reserve Bank of India, *Master Direction - Know Your Customer (KYC) Direction, 2016*, RBI/DBR/2015-16/18, Master Direction DBR.AML.BC.No.81/14.01.001/2015-16 (updated as amended). Available: https://www.rbi.org.in/

[2] W. Wu, H. Peng, and S. Yu, "YuNet: A tiny millisecond-level face detector," *Machine Intelligence Research*, vol. 20, 2023.

[3] Y. Zhong, W. Deng, J. Hu, D. Zhao, X. Li, and D. Wen, "SFace: Sigmoid-constrained hypersphere loss for robust face recognition," *IEEE Trans. Image Processing*, vol. 30, 2021.

[4] B. Desplanques, J. Thienpondt, and K. Demuynck, "ECAPA-TDNN: Emphasized channel attention, propagation and aggregation in TDNN based speaker verification," in *Proc. Interspeech*, 2020.

[5] A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, "Robust speech recognition via large-scale weak supervision," in *Proc. Int. Conf. Machine Learning (ICML)*, 2023.

[6] Gemini Team, Google, "Gemini: A family of highly capable multimodal models," 2023, arXiv:2312.11805.

[7] Government of India, *The Digital Personal Data Protection Act, 2023* (Act No. 22 of 2023), Ministry of Law and Justice, 2023. Available: https://www.meity.gov.in/

[8] P. Viola and M. Jones, "Rapid object detection using a boosted cascade of simple features," in *Proc. IEEE Computer Society Conf. Computer Vision and Pattern Recognition (CVPR)*, 2001.

[9] OpenCV, *OpenCV Model Zoo*. Available: https://github.com/opencv/opencv_zoo

[10] OpenCV Team, *OpenCV Documentation*. Available: https://docs.opencv.org/

[11] F. Schroff, D. Kalenichenko, and J. Philbin, "FaceNet: A unified embedding for face recognition and clustering," in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 2015.

[12] J. Deng, J. Guo, N. Xue, and S. Zafeiriou, "ArcFace: Additive angular margin loss for deep face recognition," in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2019.

[13] G. B. Huang, M. Ramesh, T. Berg, and E. Learned-Miller, "Labeled Faces in the Wild: A database for studying face recognition in unconstrained environments," Univ. Massachusetts, Amherst, Tech. Rep. 07-49, 2007.

[14] N. Dehak, P. J. Kenny, R. Dehak, P. Dumouchel, and P. Ouellet, "Front-end factor analysis for speaker verification," *IEEE Trans. Audio, Speech, and Language Processing*, vol. 19, no. 4, 2011.

[15] D. Snyder, D. Garcia-Romero, G. Sell, D. Povey, and S. Khudanpur, "X-vectors: Robust DNN embeddings for speaker recognition," in *Proc. IEEE Int. Conf. Acoustics, Speech and Signal Processing (ICASSP)*, 2018.

[16] A. Nagrani, J. S. Chung, and A. Zisserman, "VoxCeleb: A large-scale speaker identification dataset," in *Proc. Interspeech*, 2017.

[17] M. Ravanelli et al., "SpeechBrain: A general-purpose speech toolkit," 2021, arXiv:2106.04624.

[18] SYSTRAN, *faster-whisper: Faster Whisper transcription with CTranslate2*. Available: https://github.com/SYSTRAN/faster-whisper

[19] R. Smith, "An overview of the Tesseract OCR engine," in *Proc. Ninth Int. Conf. Document Analysis and Recognition (ICDAR)*, 2007.

[20] Y. Xu, M. Li, L. Cui, S. Huang, F. Wei, and M. Zhou, "LayoutLM: Pre-training of text and layout for document image understanding," in *Proc. 26th ACM SIGKDD Int. Conf. Knowledge Discovery & Data Mining (KDD)*, 2020.

[21] Google, *Gemini API and Google Gen AI SDK Documentation*. Available: https://ai.google.dev/

[22] International Organization for Standardization, *Information technology: Biometric performance testing and reporting, Part 1: Principles and framework*, ISO/IEC 19795-1.

[23] International Organization for Standardization, *Information technology: Biometric presentation attack detection, Part 3: Testing and reporting*, ISO/IEC 30107-3.

[24] Meta Open Source, *React Documentation*. Available: https://react.dev/

[25] Vercel, *Vercel Documentation*. Available: https://vercel.com/docs

[26] S. Ramírez, *FastAPI Documentation*. Available: https://fastapi.tiangolo.com/

[27] Hugging Face, *Hugging Face Spaces Documentation*. Available: https://huggingface.co/docs/hub/spaces

[28] M. Bayer, *SQLAlchemy Documentation*. Available: https://docs.sqlalchemy.org/

[29] Neon, *Neon Serverless Postgres Documentation*. Available: https://neon.tech/docs

[30] Microsoft, *ONNX Runtime Documentation*. Available: https://onnxruntime.ai/

[31] V. Panayotov, G. Chen, D. Povey, and S. Khudanpur, "LibriSpeech: An ASR corpus based on public domain audio books," in *Proc. IEEE Int. Conf. Acoustics, Speech and Signal Processing (ICASSP)*, 2015.

