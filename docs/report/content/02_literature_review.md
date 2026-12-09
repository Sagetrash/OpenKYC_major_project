# Chapter 2: Literature Review

## 2.1 Related Work

### 2.1.1 Face detection

Early practical face detection was dominated by the cascade of boosted Haar-like features of Viola and Jones [3], which achieved real-time speed on the hardware of 2001 but is sensitive to pose, illumination and partial occlusion. Detectors based on convolutional neural networks later replaced hand-designed features, trading additional computation for large gains in robustness. For deployment on CPUs the cost of the detector matters as much as its accuracy, and a family of compact detectors has been designed with that constraint. YuNet [7] is a convolutional detector with a very small parameter count that predicts the face box, five facial landmarks (eyes, nose tip and mouth corners) and a confidence score in a single pass. It is distributed in ONNX form through the OpenCV model zoo [28] and exposed in OpenCV as `FaceDetectorYN` [24]. OpenKYC uses it for two purposes: to locate the portrait on an identity document, and to detect the face in the live selfie before recognition. The landmarks it produces are also what allows the recogniser to align the face.

### 2.1.2 Face recognition

Modern face recognition maps an aligned face image to an embedding vector such that images of the same person lie close together. FaceNet [4] trained a network directly on a triplet loss in Euclidean space and popularised the use of a compact embedding with a distance threshold for verification. Subsequent work moved to classification-style losses with angular margins; ArcFace [5] adds an additive angular margin to the softmax loss so that embeddings of one identity cluster tightly on a hypersphere, and its embeddings are compared by cosine similarity. SFace [6] proposes a sigmoid-constrained hypersphere loss intended to make training robust to label noise, and provides a lightweight network that is also available in the OpenCV zoo [28] as `FaceRecognizerSF`. It produces a 128-dimensional embedding, and its documented cosine threshold for the authors' evaluation protocol is 0.363. The cosine similarity of two embeddings $\mathbf{a}$ and $\mathbf{b}$ is

$$ \cos(\mathbf{a},\mathbf{b}) = \frac{\mathbf{a}\cdot\mathbf{b}}{\lVert\mathbf{a}\rVert\,\lVert\mathbf{b}\rVert}. $$

Verification compares this value with a threshold chosen on a validation set to trade the false acceptance rate against the false rejection rate. These thresholds are dataset-dependent. Benchmarks such as Labeled Faces in the Wild (LFW) [17] contain mostly clean, unconstrained photographs of public figures, whereas an identity document contains a small, compressed, often scanned and sometimes laminated portrait that may be many years old. The practical consequence, observed during this project, is that a threshold taken from a clean-image benchmark can be too strict for ID-versus-selfie matching (Section 4.4.2).

### 2.1.3 Speaker verification

Speaker verification decides whether two utterances were spoken by the same person. The classical approach modelled speech with Gaussian mixture models and compared them in a universal background model framework. The i-vector approach of Dehak et al. [8] projected a whole utterance onto a low-dimensional total-variability space and scored pairs with probabilistic linear discriminant analysis or cosine distance. X-vectors [9] replaced the generative front end with a time-delay neural network trained to classify thousands of speakers on large corpora with data augmentation; the statistics-pooled hidden layer is then used as the embedding. ECAPA-TDNN [10] extended this design with channel- and context-dependent attention, residual multi-scale (Res2Net-style) blocks, multi-layer feature aggregation and attentive statistics pooling, and became a standard strong baseline on the VoxCeleb data [11]. Pretrained ECAPA models are distributed by the SpeechBrain toolkit [12] and can be exported to ONNX. The OpenKYC back end uses an ONNX export of an ECAPA-TDNN trained on VoxCeleb that produces a 192-dimensional embedding from 80-dimensional log-mel filterbank features, and compares embeddings by cosine similarity.

### 2.1.4 Speech recognition

Whisper [13] is an encoder–decoder transformer trained on a very large collection of weakly supervised audio–text pairs. It is robust to accents and noise without fine-tuning and is released in several sizes, including English-only variants. The faster-whisper project [26] re-implements Whisper inference on the CTranslate2 engine, which supports 8-bit integer quantisation on CPUs and reduces memory and latency compared with the reference implementation; it also integrates a voice-activity filter that skips non-speech segments. OpenKYC runs the `base.en` model through faster-whisper on the server, so that transcription is identical in every browser and no audio is sent to a third-party recogniser.

### 2.1.5 Document reading and understanding

Text recognition from images has a long open-source tradition in the Tesseract engine [14], which performs character recognition with a trained recurrent model after classical layout analysis. For identity documents a plain transcript is not sufficient: the application needs to know which printed string is the name, which is the date of birth and which is the document number. Layout-aware pre-trained models such as LayoutLM [15] jointly model text tokens and their two-dimensional positions to support such key–value extraction after fine-tuning on annotated forms. More recently, multimodal large language models such as Gemini [16] accept an image together with an instruction and can return structured output that follows a given schema, without a separate OCR stage or layout-specific training, and are available through an API with a free usage tier [27]. This approach is attractive for a project that must handle several document layouts at no cost, but it introduces a cloud dependency, non-deterministic output and a confidence value that is self-reported by the model rather than calibrated. OpenKYC adopts it for OCR and records the model's confidence value as an input to the document score, while discussing in Chapter 6 how an on-premises alternative could replace it.

### 2.1.6 Commercial electronic KYC

Several vendors, among them Onfido, Jumio, IDfy and Persona, offer hosted identity verification. At a general level, such products combine capture software development kits for mobile and web, document classification and data extraction for a large catalogue of identity documents, selfie comparison with some form of liveness or presentation-attack detection, checks against external data sources where the law allows, and dashboards and case-management tools for compliance teams. They are typically sold on a per-verification basis through an API. Their detailed accuracy, pricing and feature sets change over time and are not reproduced here; the point of the comparison in this report is the category of solution, not any particular product. For the purposes of this project the relevant differences from OpenKYC are that the commercial services are operated for production use, may be independently assessed, and include dedicated anti-spoofing models, whereas OpenKYC is an open, inspectable and zero-cost teaching platform without those capabilities.

### 2.1.7 Evaluation of biometric systems

Biometric verification systems are evaluated with error rates at a given decision threshold. The false acceptance rate (FAR) is the fraction of impostor comparisons wrongly accepted; the false rejection rate (FRR) is the fraction of genuine comparisons wrongly rejected. Sweeping the threshold yields a trade-off curve, and the equal error rate (EER) is the value at which FAR and FRR coincide. The international standard on biometric performance testing and reporting defines these quantities and the associated reporting practice [19]. Resistance to presentation attacks such as printed photographs or replayed audio is measured separately and is the subject of a different standard [20]. This report follows the first of these conventions for its planned evaluation (Section 5.4.4) and, because liveness is not implemented, makes no claim relevant to the second.

## 2.2 Comparative Study

Table 2.1 compares the candidate technologies for each task in qualitative terms. The ratings are relative judgements derived from the literature and from the constraints of this project (CPU-only hosting, no payment, personal data kept local where possible); they are not measurements.

The selection principle was to prefer, for every task, the smallest open model that runs acceptably on a CPU, and to accept a cloud dependency only where no comparable local option was available at zero cost. The only such dependency is the document reading step. The comparison also shows why the face-recognition choice is a compromise: ArcFace-class models would probably give better accuracy on difficult images, but the OpenCV zoo SFace model runs without any additional deep-learning framework, which keeps the container small and the cold start short.

**Table 2.1: Qualitative comparison of candidate approaches**

| Task | Approach | Accuracy | Cost | Privacy | Deployability on free CPU hosting | Used in OpenKYC |
|---|---|---|---|---|---|---|
| Face detection | Haar cascade [3] | Low under pose or lighting variation | Free | Local | Excellent | No |
| Face detection | YuNet [7] | High for frontal faces, provides landmarks | Free | Local | Excellent (very small model) | Yes |
| Face recognition | FaceNet-class embeddings [4] | High | Free if self-hosted | Local | Moderate (larger models, framework dependencies) | No |
| Face recognition | ArcFace-class embeddings [5] | Very high on large benchmarks | Free if self-hosted | Local | Moderate to good | No |
| Face recognition | SFace [6] | Good | Free | Local | Excellent (OpenCV only, ~40 MB model) | Yes |
| Speaker verification | i-vector / PLDA [8] | Moderate | Free | Local | Good | No |
| Speaker verification | x-vector [9] | Good | Free | Local | Good | No |
| Speaker verification | ECAPA-TDNN [10] | High on VoxCeleb-style data | Free | Local | Good (ONNX, ~80 MB) | Yes |
| Speech recognition | Browser speech recognition | Variable by browser | Free | Audio may be sent to the browser vendor | Excellent but inconsistent across browsers | Removed |
| Speech recognition | Whisper `base.en` via faster-whisper [13], [26] | Good for short English phrases | Free | Local | Good (CPU, int8) | Yes |
| Document extraction | Tesseract plus rules [14] | Good on clean print, weak on layouts | Free | Local | Excellent | No |
| Document extraction | Layout-aware models [15] | High after fine-tuning | Free if self-hosted, but needs training data | Local | Moderate | No |
| Document extraction | Multimodal LLM [16], [27] | High across layouts, no training | Free tier with quota | Image sent to the API provider | Excellent (no local model) | Yes |
| Whole system | Commercial eKYC services | High, independently assessed | Per-verification fee | Data processed by vendor | Hosted | No |

## 2.3 Feasibility Study

### 2.3.1 Technical Feasibility

Each component has been demonstrated to be technically adequate by the project itself. The detector, recogniser and speaker network are exported to ONNX and executed on the CPU through OpenCV and ONNX Runtime [24], [25], the speech model runs on the CPU in 8-bit precision, and the document reading is a single API call. The backend is a Python 3.13 service written with FastAPI [21] and SQLAlchemy [23]; the front end uses standard browser APIs for the camera, microphone, audio decoding and speech synthesis. The skills required (Python web development, basic signal processing, deep-learning inference, and React) are within the scope of the B.Tech curriculum. The principal technical risks identified at the start were the memory and start-up time of the models on shared free hardware, the variability of browser speech recognition, and the availability of the free Gemini quota. They were addressed, respectively, by choosing small models and a start-up warm-up routine, by moving speech recognition to the server, and by implementing an automatic model fallback (Section 4.4.9).

### 2.3.2 Economic Feasibility

The project was designed to cost nothing to build or to run at demonstration scale. Table 2.2 lists the components and the basis on which each is free.

**Table 2.2: Zero-cost technology stack**

| Need | Component | Basis for zero cost |
|---|---|---|
| Source hosting and CI | GitHub and GitHub Actions | Free plan |
| Back-end runtime | Hugging Face Spaces, Docker, CPU basic | Free hardware tier [31] |
| Front-end hosting | Vercel static hosting | Free plan [32] |
| Database (production) | Neon serverless PostgreSQL | Free plan [33] |
| Database (development) | SQLite | Public domain, embedded |
| Document reading and question phrasing | Google Gemini API, Flash-Lite model | Free usage tier with rate limits [27] |
| Face detection and recognition | YuNet, SFace through OpenCV | Open-source licences [24], [28] |
| Speaker verification | ECAPA-TDNN ONNX with ONNX Runtime | Open-source licences [12], [25] |
| Speech recognition | faster-whisper, Whisper `base.en` | Open-source licences [26] |
| Speech synthesis | Browser `speechSynthesis` | Provided by the browser |
| Languages and frameworks | Python, FastAPI, React, Vite, Tailwind CSS | Open-source licences [21], [22], [29], [30] |

Free tiers are subject to change and rate limits, and sleeping or throttled instances add latency; they are suitable for a demonstration and a pilot, not for sustained production load. The economic case therefore rests on development and evaluation cost rather than on a production cost model. A production deployment would need paid compute, a model-hosting arrangement for document reading, and compliance review, none of which is estimated here.

### 2.3.3 Operational Feasibility

The target users are an applicant, who needs only a laptop or phone with a camera, a microphone and a modern browser, and an administrator, who reviews sessions through a dashboard. The applicant flow was reduced to five screens with a progress sidebar, clear error messages for denied camera or microphone permissions, and a typed-answer option during the call for situations in which speech is impractical. Operations are kept simple: the back end is a single container with a health-check endpoint, configuration is by environment variables, the schema is created automatically at start-up, and the same code runs against SQLite and PostgreSQL. Maintenance consists of updating dependencies, which the lock files make reproducible, and monitoring the free-tier quotas. The main operational limitation is that the free back-end tier suspends idle instances, so the first request after a pause can take tens of seconds (Chapter 5).
