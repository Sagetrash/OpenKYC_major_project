# Chapter 1: Introduction

## 1.1 Background of the Study

Digital onboarding requires financial institutions and online services to verify a remote applicant's identity without an in-person branch visit. In India, the Reserve Bank of India (RBI) Master Direction on Know Your Customer (KYC) [1] defines several identification channels, including the Video-based Customer Identification Process (V-CIP), in which an official conducts a live audio-visual session, compares the applicant with their identity document, and records an auditable trail.

Manual V-CIP does not scale well: staff time grows linearly with applicants, and most checks—reading document fields, comparing faces, and asking knowledge questions—are routine. Modern CPU-friendly neural networks for face detection [7], face recognition [6], speaker embeddings [10], open-source speech recognition [13], and multimodal document understanding [16] can automate these checks. Commercial eKYC vendors offer hosted pipelines, but their per-verification pricing, closed models, and third-party data retention make them unsuitable for student research and small pilots, especially under the data-minimisation principles of the Digital Personal Data Protection Act, 2023 [2]. OpenKYC explores a zero-cost, explainable, and privacy-preserving alternative built on open-source and free-tier components. It is an educational prototype and is not certified for regulated onboarding.

## 1.2 Problem Statement

Remote identity verification must establish document validity, biometric match, and active applicant knowledge. Existing options leave five gaps for academic and small-scale use:

1. **Manual V-CIP cost:** High per-applicant staff time and limited operating hours.
2. **Commercial eKYC opacity:** Per-call fees, black-box thresholds, and third-party media retention.
3. **Single-modality fragility:** Face matching alone cannot confirm document knowledge; voice alone says nothing about the document.
4. **Excessive data retention:** Many prototypes retain raw images, audio, and PII indefinitely.
5. **Unexplained fusion:** Combining noisy biometric signals without documented weights or rules prevents auditing.

This project addresses these gaps by building a zero-cost, multi-modal verification platform that fuses document, face, voice, and conversational evidence into an explainable 0–100 decision while erasing transient personal data upon finalisation.

## 1.3 Objectives of the Project

1. Extract at least four identity fields plus issuing country and expiry date, and crop the ID portrait, without per-layout templates.
2. Implement CPU-based one-to-one face verification between the ID portrait and a live selfie with a configurable threshold.
3. Implement text-independent speaker verification from two short clips and reuse the enrolment embedding during the call.
4. Conduct a 3-question spoken AI call transcribed on the server by an open-source model, grading numeric challenges deterministically.
5. Fuse all completed signals into a calibrated 0–100 trust score with documented weights, bands, and stricter-only hard rules.
6. Persist an audit trail and non-identifying scores, erase transient PII at finalisation, and never store raw images or audio.
7. Provide a key-protected administrator dashboard with aggregate statistics, a 7-day trend, and per-session audit inspection.
8. Verify the back end with automated tests, configure zero-cost deployment, and define a reproducible FAR/FRR/EER evaluation protocol.

## 1.4 Scope of the Project

**In scope:** End-to-end 5-step applicant workflow (document OCR/crop, selfie face match, voice enrolment/verification, AI call with server STT, deterministic decision engine), session persistence and audit trail, admin dashboard, technical inspector, automated tests, and Docker/Vercel/Neon deployment.

**Out of scope (Chapter 6):** Liveness/anti-spoofing capture (`LIVENESS_REQUIRED` is supported in the decision engine but no frontend signal is captured yet), document security-feature/QR/MRZ verification, regulatory V-CIP certification, non-English speech recognition, and production hardening (rate limiting, per-user auth).

## 1.5 Organisation of the Report

Chapter 2 reviews related work, candidate technologies, and feasibility. Chapter 3 presents the system architecture, UML/DFD/ER diagrams, database schema, API, and security design. Chapter 4 details tools, requirements, modules, and algorithms. Chapter 5 covers testing, application screenshots, performance observations, and the biometric evaluation protocol. Chapter 6 concludes with achievements, limitations, and future scope, followed by references and the user manual.
