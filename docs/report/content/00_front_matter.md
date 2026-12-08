# MAJOR PROJECT REPORT

on

# OpenKYC: A Multi-Modal Biometric Identity Verification Platform with an AI-Driven Verification Call

Submitted in partial fulfilment of the requirements for the award of the degree of

**BACHELOR OF TECHNOLOGY**

in

**COMPUTER SCIENCE AND ENGINEERING**

Submitted By:

Ayush Sharma (23BCON1435)
Yash Sharma (23BCON1434)

Under the Supervision of

Mr. Abhinav Kumar
(Assistant Professor)

Department of Computer Science and Engineering
JECRC University, Jaipur
Session: 2025–26

---

# DECLARATION

We, Ayush Sharma and Yash Sharma, certify that the major project work embodied in this report, entitled "OpenKYC: A Multi-Modal Biometric Identity Verification Platform with an AI-Driven Verification Call", is our own bona fide work, carried out by us under the supervision of Mr. Abhinav Kumar (Assistant Professor) in the Department of Computer Science and Engineering, JECRC University, Jaipur. The work is original and has not been submitted earlier, as a whole or in part, for the award of any degree or diploma at this or any other institution or university in India or abroad. All third-party libraries, models, datasets and publications used in the work have been acknowledged in the text and in the list of references.

Date: ____________________
Place: Jaipur

Signature of Students
Ayush Sharma (Reg. No. 23BCON1435)
Yash Sharma (Reg. No. 23BCON1434)

Counter Signature
Mr. Abhinav Kumar (Guide)

---

# CERTIFICATE

This is to certify that the Major Project titled "OpenKYC: A Multi-Modal Biometric Identity Verification Platform with an AI-Driven Verification Call" has been successfully completed by Ayush Sharma (Reg. No. 23BCON1435) and Yash Sharma (Reg. No. 23BCON1434) under my supervision during the VII Semester of B.Tech. (CSE), JECRC University, Jaipur, in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology in Computer Science and Engineering.

(Project Guide Signature)
Name: Mr. Abhinav Kumar
Designation: Assistant Professor

(HOD Signature)
Name: ____________________
Head, Department of CSE

(Dean Signature)
Dean, School of Engineering

Date: ____________________

---

# ACKNOWLEDGEMENT

We express our sincere gratitude to our project guide, Mr. Abhinav Kumar, Assistant Professor, for the direction, patient reviews and candid feedback that shaped this work from the first proposal to the final report. We are thankful to the Head of the Department of Computer Science and Engineering, and to the faculty of the department for providing the academic environment and the facilities needed to complete the project.

We also thank JECRC University, Jaipur, for giving undergraduate students the opportunity to take up a substantial engineering project, and our classmates and friends who volunteered to test the application and pointed out problems that we would otherwise have missed. This project depends heavily on open-source software and on free public documentation; we are grateful to the maintainers and researchers who make such work available. Finally, we thank our families for their constant support and encouragement.

Ayush Sharma (23BCON1435)
Yash Sharma (23BCON1434)

---

# ABSTRACT

*Financial institutions must confirm that a remote applicant is the person named on a government identity document, yet manual video verification is slow and costly, and commercial automated services are priced beyond the reach of small organisations and students. This project presents OpenKYC, a web-based platform that automates the main steps of remote identity verification using only free-tier and open-source components. A React single-page application guides the applicant through five steps: document upload, selfie capture, voice enrolment, a short spoken question-and-answer call, and a final decision. A FastAPI back end extracts identity fields from the document with the Gemini multimodal model, detects and compares faces with the YuNet and SFace networks, verifies the speaker with an ECAPA-TDNN embedding, transcribes spoken answers with a locally hosted Whisper model, and grades them deterministically. A decision engine converts each cosine similarity into a calibrated score, fuses the scores with fixed weights and applies hard rules to produce an approve, review or reject outcome. Identity fields and voice embeddings are held only transiently and erased when a session is finalised; raw images and audio are never stored. The implementation passes 41 automated tests and completed a sample end-to-end verification with a trust score of about 92.8. Biometric error rates on public datasets remain to be measured.*

**Keywords:** electronic KYC, speaker embeddings, score-level fusion, speech transcription, privacy by design, open-source computer vision, liveness

---

# LIST OF ABBREVIATIONS

| Abbreviation | Expansion |
|---|---|
| AI | Artificial Intelligence |
| API | Application Programming Interface |
| ASR | Automatic Speech Recognition |
| CKYCR | Central KYC Records Registry |
| CNN | Convolutional Neural Network |
| CORS | Cross-Origin Resource Sharing |
| CPU | Central Processing Unit |
| CRUD | Create, Read, Update, Delete |
| DFD | Data Flow Diagram |
| DPDP | Digital Personal Data Protection (Act, 2023) |
| EER | Equal Error Rate |
| ER | Entity–Relationship |
| FAR | False Acceptance Rate |
| FRR | False Rejection Rate |
| HTTP(S) | Hypertext Transfer Protocol (Secure) |
| ID | Identity Document |
| JSON | JavaScript Object Notation |
| KYC | Know Your Customer |
| LFW | Labeled Faces in the Wild |
| LLM | Large Language Model |
| OCR | Optical Character Recognition |
| ONNX | Open Neural Network Exchange |
| ORM | Object–Relational Mapping |
| PII | Personally Identifiable Information |
| RBI | Reserve Bank of India |
| REST | Representational State Transfer |
| RMS | Root Mean Square |
| SPA | Single-Page Application |
| SQL | Structured Query Language |
| STT | Speech-to-Text |
| TTS | Text-to-Speech |
| UI | User Interface |
| UML | Unified Modelling Language |
| UUID | Universally Unique Identifier |
| V-CIP | Video-based Customer Identification Process |
| VAD | Voice Activity Detection |
| WAV | Waveform Audio File Format |
