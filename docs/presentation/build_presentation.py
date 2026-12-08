"""Build OpenKYC_Major_Project.pptx (23 slides) from the university PPTX template."""
from __future__ import annotations

from pathlib import Path

import pptx
from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
FIG_DIR = REPO / "docs" / "report" / "figures"
TEMPLATE = Path(
    "/home/sage/.gemini/antigravity/brain/8a4789c2-6c31-483d-8d2d-7deb0a033c52/scratch/PPT Format for Major Project.pptx"
)
OUT_PPTX = ROOT / "OpenKYC_Major_Project.pptx"

FONT = "Times New Roman"
INK = RGBColor(0x1E, 0x1E, 0x1E)
ACCENT = RGBColor(0x3F, 0x51, 0xB5)
MUTED = RGBColor(0x55, 0x55, 0x55)
CARD_BG = RGBColor(0xF4, 0xF5, 0xF8)
BORDER = RGBColor(0xC5, 0xCA, 0xE9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def style_run(run, size: float, bold: bool = False, italic: bool = False, color: RGBColor = INK) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def set_text_tnr(shape, lines: list[tuple[str, float, bool, RGBColor]], align=PP_ALIGN.LEFT) -> None:
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, (txt, sz, bld, col) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = txt
        style_run(r, sz, bold=bld, color=col)


def add_header(slide, title: str, subtitle: str = "") -> None:
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.18), Inches(9.2), Inches(0.88))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    style_run(r, 25, bold=True, color=WHITE)
    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitle
        style_run(r2, 13, italic=True, color=RGBColor(0xFF, 0xEB, 0xEE))


def add_footer(slide, slide_num: int, total: int = 23) -> None:
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(9.5), Inches(0.32))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = f"OpenKYC — BCO519A Major Project (JECRC University, 2025–26)   |   Slide {slide_num} of {total}"
    style_run(r, 10.5, color=MUTED)


def add_bullets(slide, left: float, top: float, width: float, height: float,
                items: list[tuple[str, str]], font_sz: float = 15, space_after: float = 8) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.2
        r0 = p.add_run()
        r0.text = "• "
        style_run(r0, font_sz, bold=True, color=ACCENT)
        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            style_run(r1, font_sz, bold=True, color=INK)
        r2 = p.add_run()
        r2.text = body
        style_run(r2, font_sz, bold=False, color=INK)


def add_card(slide, left: float, top: float, width: float, height: float,
             heading: str, items: list[tuple[str, str]], font_sz: float = 14) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = BORDER
    box.line.width = Pt(1)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.14)
    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = heading
    style_run(r0, font_sz + 2, bold=True, color=ACCENT)
    for lead, body in items:
        p = tf.add_paragraph()
        p.space_after = Pt(5)
        p.line_spacing = 1.15
        rb = p.add_run()
        rb.text = "• "
        style_run(rb, font_sz, bold=True, color=ACCENT)
        if lead:
            rl = p.add_run()
            rl.text = lead + " "
            style_run(rl, font_sz, bold=True, color=INK)
        r = p.add_run()
        r.text = body
        style_run(r, font_sz, color=INK)


def add_image_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / w_px
    w = max_w
    h = w * aspect
    if h > max_h:
        h = max_h
        w = h / aspect
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_screenshot_placeholder(slide, left: float, top: float, width: float, height: float,
                               title: str, path_str: str) -> None:
    img = Path(__file__).resolve().parents[2] / path_str
    if img.exists():
        from PIL import Image
        iw, ih = Image.open(img).size
        cap_h = 0.32
        h = height - cap_h
        w = min(width, h * iw / ih)
        h = w * ih / iw
        pic = slide.shapes.add_picture(str(img), Inches(left + (width - w) / 2), Inches(top), Inches(w), Inches(h))
        pic.line.color.rgb = MUTED
        pic.line.width = Pt(0.75)
        tb = slide.shapes.add_textbox(Inches(left), Inches(top + h + 0.02), Inches(width), Inches(cap_h))
        cp = tb.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = title
        style_run(cr, 12, bold=True, color=INK)
        return
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = MUTED
    box.line.width = Pt(1.2)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(4)
    r1 = p1.add_run()
    r1.text = title
    style_run(r1, 13.5, bold=True, color=INK)
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = f"[Screenshot Placeholder]\n{path_str}"
    style_run(r2, 11, italic=True, color=MUTED)


def add_table(slide, left: float, top: float, width: float, height: float,
              rows: list[list[str]], font_sz: float = 12.5) -> None:
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT if r_i == 0 else (CARD_BG if r_i % 2 == 1 else WHITE)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            style_run(r, font_sz, bold=(r_i == 0), color=WHITE if r_i == 0 else INK)


def main() -> None:
    prs = pptx.Presentation(str(TEMPLATE))
    blank_layout = prs.slide_layouts[6]  # Blank

    # --- Slide 1: Title Slide (edit template slide 0 in place) ---
    s1 = prs.slides[0]
    set_text_tnr(s1.shapes[1], [
        ("Major Project Presentation", 24, True, ACCENT),
        ("on", 16, False, MUTED),
        ("OpenKYC: A Multi-Modal Biometric Identity Verification Platform\nwith an AI-Driven Verification Call", 26, True, INK),
    ], align=PP_ALIGN.CENTER)
    set_text_tnr(s1.shapes[2], [
        ("Submitted By:", 14, True, ACCENT),
        ("Ayush Sharma (23BCON1435)", 14, True, INK),
        ("Yash Sharma (23BCON1434)", 14, True, INK),
    ], align=PP_ALIGN.LEFT)
    set_text_tnr(s1.shapes[4], [
        ("Under the Supervision of:", 14, True, ACCENT),
        ("Mr. Abhinav Kumar", 14, True, INK),
        ("Assistant Professor", 13, False, INK),
    ], align=PP_ALIGN.LEFT)
    s1.shapes[5].left = Inches(1.2)
    s1.shapes[5].width = Inches(8.4)
    set_text_tnr(s1.shapes[5], [
        ("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 17, True, WHITE),
        ("JECRC University, Jaipur", 14.5, True, WHITE),
    ], align=PP_ALIGN.CENTER)

    # --- Slide 2: Contents (edit template slide 1 in place) ---
    s2 = prs.slides[1]
    set_text_tnr(s2.shapes[2], [("Contents", 28, True, WHITE)], align=PP_ALIGN.CENTER)
    # Remove template's bulleted shape 3 and replace with clean textbox
    sp3 = s2.shapes[3]._element
    sp3.getparent().remove(sp3)
    tb_c = s2.shapes.add_textbox(Inches(0.65), Inches(1.45), Inches(12.0), Inches(5.3))
    set_text_tnr(tb_c, [
        ("1. Introduction & Problem Statement (Background, motivation, objectives)", 16.5, False, INK),
        ("2. System Design (Three-tier architecture, UML, DFD, ER diagrams)", 16.5, False, INK),
        ("3. Methodology (OCR, YuNet/SFace, ECAPA-TDNN, Whisper STT, Decision Engine)", 16.5, False, INK),
        ("4. Tools & Technology Used (FastAPI, React 19, ONNX Runtime, Gemini, Neon/Vercel)", 16.5, False, INK),
        ("5. Roles & Responsibilities", 16.5, False, INK),
        ("6. Implementation (Backend services, privacy controls, frontend & admin console)", 16.5, False, INK),
        ("7. Testing & Results (41 automated tests, latency, screenshots, evaluation protocol)", 16.5, False, INK),
        ("8. Conclusion & Future Scope", 16.5, False, INK),
        ("9. References & Thank You", 16.5, False, INK),
    ], align=PP_ALIGN.LEFT)
    add_footer(s2, 2)

    # --- Slide 3: Reuse template slide 2 (clear instructions) for Introduction ---
    s3 = prs.slides[2]
    for sh in list(s3.shapes):
        sp = sh._element
        sp.getparent().remove(sp)
    add_header(s3, "Introduction & Background", "Remote KYC and RBI V-CIP context")
    add_card(s3, 0.55, 1.35, 5.9, 5.4, "Why Remote Identity Verification?", [
        ("Digital Onboarding:", "Banks, NBFCs, and fintech apps acquire customers remotely without branch visits."),
        ("RBI V-CIP:", "Requires live audio-visual interaction, portrait comparison, and an auditable trail [1]."),
        ("Routine Checks:", "Reading ID fields, matching faces, and asking knowledge questions are repetitive."),
    ], font_sz=15)
    add_card(s3, 6.85, 1.35, 5.9, 5.4, "OpenKYC Solution", [
        ("Zero-Cost Stack:", "Built entirely with open-source models and free-tier cloud hosting."),
        ("Multi-Modal:", "Combines ID OCR, face match, speaker verification, and an AI call."),
        ("Privacy by Design:", "Raw media is never stored; transient PII is wiped on finalisation."),
    ], font_sz=15)
    add_footer(s3, 3)

    def new_slide(title: str, subtitle: str = "", num: int = 0):
        sl = prs.slides.add_slide(blank_layout)
        add_header(sl, title, subtitle)
        add_footer(sl, num)
        return sl

    # --- Slide 4: Problem Statement & Objectives ---
    s4 = new_slide("Problem Statement & Objectives", "Addressing cost, opacity, and data-minimisation gaps", 4)
    add_card(s4, 0.55, 1.35, 5.9, 5.4, "Problem Statement", [
        ("Manual V-CIP:", "Slow, linear staff cost, limited to staffed hours."),
        ("Commercial eKYC:", "Per-verification fees, opaque thresholds, third-party media retention."),
        ("Single-Modality Fragility:", "Face match alone cannot verify document knowledge."),
    ], font_sz=14.5)
    add_card(s4, 6.85, 1.35, 5.9, 5.4, "Core Objectives", [
        ("Template-Free OCR:", "Extract ID fields + crop portrait without per-layout rules."),
        ("CPU Biometrics:", "YuNet + SFace face match; ECAPA-TDNN speaker verification."),
        ("AI Call:", "3-question spoken call with server-side Whisper STT & safe grading."),
        ("Explainable Fusion:", "0–100 trust score with documented weights and hard rules."),
    ], font_sz=14.5)

    # --- Slide 5: System Architecture ---
    s5 = new_slide("System Design: Three-Tier Architecture", "Stateless FastAPI backend, React 19 SPA, PostgreSQL/SQLite", 5)
    add_image_fit(s5, FIG_DIR / "fig_architecture.png", 0.45, 1.25, 8.6, 5.7)
    add_card(s5, 9.2, 1.35, 3.6, 5.4, "Key Architectural Choices", [
        ("Tier 1 (Vercel):", "React 19 SPA, Web Audio 16 kHz WAV, energy VAD."),
        ("Tier 2 (HF Spaces):", "FastAPI + ONNX Runtime + faster-whisper on CPU."),
        ("Tier 3 (Neon):", "SQLAlchemy 2 with UTCDateTime and audit trail."),
        ("External:", "Gemini API with 429/503 model fallback."),
    ], font_sz=13)

    # --- Slide 6: Use Case Diagram ---
    s6 = new_slide("System Design: Use Case Diagram", "Applicant, Compliance Admin, and Gemini API interactions", 6)
    add_image_fit(s6, FIG_DIR / "fig_usecase.png", 0.45, 1.25, 8.3, 5.7)
    add_card(s6, 8.95, 1.35, 3.85, 5.4, "Actors & Scope", [
        ("Applicant:", "5-step verification wizard, JSON report download, Tech Inspector."),
        ("Compliance Admin:", "Key-gated dashboard, status filtering, session audit drawer."),
        ("Gemini API:", "Secondary actor for OCR, question phrasing, free-text judging."),
    ], font_sz=13.5)

    # --- Slide 7: Activity Diagram ---
    s7 = new_slide("System Design: Activity Diagram", "End-to-end session lifecycle from Start to Finalisation", 7)
    add_image_fit(s7, FIG_DIR / "fig_activity.png", 0.55, 1.22, 6.2, 5.75)
    add_card(s7, 7.0, 1.4, 5.75, 5.3, "Session Flow Highlights", [
        ("Step 1 (Document):", "OCR extracts fields; YuNet crops portrait; retry on failure."),
        ("Step 2 (Selfie):", "Live webcam capture compared against ID portrait."),
        ("Step 3 (Voice):", "Two >= 1 s clips compared; enrolment embedding kept transiently."),
        ("Step 4 (AI Call):", "3 questions spoken; VAD ends recording; server transcribes & grades."),
        ("Step 5 (Finalize):", "Decision engine scores; transient PII erased in same commit."),
    ], font_sz=14)

    # --- Slide 8: DFDs ---
    s8 = new_slide("System Design: Data Flow Diagrams", "Level 0 Context (left) and Level 1 Process Decomposition (right)", 8)
    add_image_fit(s8, FIG_DIR / "fig_dfd0.png", 0.45, 1.3, 5.3, 5.5)
    add_image_fit(s8, FIG_DIR / "fig_dfd1.png", 5.9, 1.3, 6.95, 5.5)

    # --- Slide 9: ER Diagram ---
    s9 = new_slide("System Design: ER Diagram & Transient-PII Model", "Two relational tables separating permanent scores from transient PII", 9)
    add_image_fit(s9, FIG_DIR / "fig_er.png", 0.45, 1.25, 8.3, 5.7)
    add_card(s9, 8.95, 1.35, 3.85, 5.4, "Privacy-by-Design Schema", [
        ("Permanent:", "Document type/country, similarities, call score, decision, audit events."),
        ("Transient:", "transient_identity, transient_voice_embedding, transient_call_state."),
        ("Wipe on Finalize:", "All three transient_* columns set to NULL in one transaction."),
        ("Zero Raw Media:", "Images and audio are never written to disk or DB."),
    ], font_sz=13.5)

    # --- Slide 10: Methodology - Document OCR ---
    s10 = new_slide("Methodology: Document OCR & Portrait Cropping", "Structured Gemini extraction and YuNet face localisation", 10)
    add_image_fit(s10, FIG_DIR / "fig_sequence_document.png", 0.45, 1.25, 7.8, 5.7)
    add_card(s10, 8.45, 1.35, 4.35, 5.4, "Pipeline Details", [
        ("Structured OCR:", "Gemini extracts 6 fields + confidence constrained by Pydantic schema."),
        ("Model Fallback:", "Retries gemini-2.5-flash / gemini-flash-latest on 429/503."),
        ("Portrait Crop:", "YuNet (score >= 0.6, NMS 0.3) selects best face + 20% padding."),
    ], font_sz=13.5)

    # --- Slide 11: Methodology - Face & Voice ---
    s11 = new_slide("Methodology: Face & Speaker Biometrics", "CPU-based ONNX inference with cosine similarity", 11)
    add_card(s11, 0.55, 1.35, 5.9, 5.4, "Face Verification (YuNet + SFace)", [
        ("Detection:", "YuNet predicts bounding box and 5 facial landmarks."),
        ("Alignment:", "SFace.alignCrop maps landmarks to canonical pose."),
        ("Embedding:", "128-d feature vector compared via cosine similarity."),
        ("Threshold:", "Default τ_face = 0.30 (configurable via FACE_REC_THRESHOLD)."),
    ], font_sz=14.5)
    add_card(s11, 6.85, 1.35, 5.9, 5.4, "Speaker Verification (ECAPA-TDNN)", [
        ("Audio Prep:", "Client resamples mic audio to 16 kHz mono 16-bit PCM WAV."),
        ("Features:", "80-band log-mel filterbank (25 ms window, 10 ms hop, CMN)."),
        ("Embedding:", "192-d L2-normalised vector via ONNX Runtime."),
        ("Threshold:", "Default τ_voice = 0.65; reused during AI call answers."),
    ], font_sz=14.5)

    # --- Slide 12: Methodology - AI Call ---
    s12 = new_slide("Methodology: AI Verification Call & Grading", "Server-side Whisper STT and injection-resistant grading", 12)
    add_image_fit(s12, FIG_DIR / "fig_sequence_call.png", 0.45, 1.25, 7.8, 5.7)
    add_card(s12, 8.45, 1.35, 4.35, 5.4, "Call & Security Controls", [
        ("Challenges:", "Up to 3 questions from ID fields (year, last-4, country, month, doctype)."),
        ("STT:", "faster-whisper base.en (CPU int8, beam=1, VAD filter)."),
        ("Numeric Grading:", "Deterministic number normalisation; never sent to LLM."),
        ("Free-Text Judge:", "<answer>-fenced Gemini judge for country/doctype only."),
    ], font_sz=13)

    # --- Slide 13: Methodology - Decision Engine ---
    s13 = new_slide("Methodology: Calibration & Decision Engine", "Piecewise-linear normalisation, weighted fusion, and hard rules", 13)
    add_image_fit(s13, FIG_DIR / "fig_calibration.png", 0.45, 1.28, 6.2, 2.75)
    add_card(s13, 0.45, 4.15, 6.2, 2.75, "Weights & Bands", [
        ("Weights:", "Face 0.30, Doc 0.20, Voice 0.20, Call 0.20, Liveness 0.10."),
        ("Bands:", ">= 75 Approved; 50–74.99 Manual Review; < 50 Rejected."),
        ("Hard Rules:", "Expired doc / face mismatch / liveness fail -> Reject."),
    ], font_sz=13)
    add_image_fit(s13, FIG_DIR / "fig_decision_flow.png", 6.8, 1.25, 6.0, 5.7)

    # --- Slide 14: Tools & Technology ---
    s14 = new_slide("Tools & Technology Used", "Open-source stack and zero-cost cloud deployment", 14)
    add_table(s14, 0.55, 1.35, 12.2, 5.4, [
        ["Layer", "Technologies & Versions", "Role"],
        ["Back End API", "Python 3.13, FastAPI 0.141, Uvicorn 0.53, Pydantic 2.13", "Stateless REST API and schema validation"],
        ["Database", "SQLAlchemy 2.0, SQLite (dev), Neon PostgreSQL + psycopg 3.3", "Session persistence and audit trail"],
        ["Vision & Voice", "OpenCV 5.0 (YuNet, SFace), ONNX Runtime 1.30 (ECAPA-TDNN)", "CPU-only face & speaker biometrics (~117 MB)"],
        ["Speech & LLM", "faster-whisper 1.2.1 (base.en, int8), google-genai 2.23 (Gemini)", "Server STT, document OCR, question phrasing"],
        ["Front End", "React 19, TypeScript 6.0, Vite 8.3, Tailwind CSS 4.3, Bun 1.4", "5-step console, Web Audio WAV, VAD, Admin UI"],
        ["Deploy & CI", "Docker (port 7860), Hugging Face Spaces, Vercel, GitHub Actions", "Automated CI tests/lint and zero-cost hosting"],
    ], font_sz=12.5)

    # --- Slide 15: Roles & Responsibilities ---
    s15 = new_slide("Roles & Responsibilities", "Project ownership and module responsibilities", 15)
    add_table(s15, 0.55, 1.55, 12.2, 4.6, [
        ["Member", "Registration No.", "Assigned Modules & Responsibilities"],
        ["Ayush Sharma", "23BCON1435", "Back end: FastAPI services, document OCR, face and voice biometrics, AI verification call and Whisper STT, decision engine, database and audit trail, deployment"],
        ["Yash Sharma", "23BCON1434", "Front end: React verification console, camera and audio capture, voice activity detection, admin dashboard, light/dark theme, UI testing"],
    ], font_sz=13.5)

    # --- Slide 16: Implementation - Backend ---
    s16 = new_slide("Implementation: Backend & Privacy Controls", "Thin routers, service layer, and transient-PII erasure", 16)
    add_bullets(s16, 0.6, 1.4, 12.1, 5.4, [
        ("Thin Routers (api/v1/):", "Validate multipart/JSON inputs and delegate to services/."),
        ("Background STT Warm-Up:", "lifespan thread loads base.en and runs a dummy pass at start-up."),
        ("Transcript Priority:", "Typed answer > server Whisper > browser fallback; never logged."),
        ("Idempotent Finalisation:", "Computes decision, wipes transient_* to NULL, logs session_finalized."),
        ("Admin Protection:", "X-Admin-Key checked with secrets.compare_digest when ADMIN_API_KEY is set."),
    ], font_sz=16, space_after=14)

    # --- Slide 17: Implementation - Frontend ---
    s17 = new_slide("Implementation: Frontend & Admin Console", "Secure verification console with client-side audio processing", 17)
    add_bullets(s17, 0.6, 1.4, 12.1, 5.4, [
        ("Five-Step Wizard:", "Document -> Selfie -> Voice -> AI Call -> Decision with progress sidebar."),
        ("Client Audio Pipeline:", "OfflineAudioContext resamples mic audio to 16 kHz mono 16-bit WAV."),
        ("Energy-Based VAD:", "AnalyserNode RMS hysteresis (speech > 0.03, quiet < 0.015 for 1.5 s)."),
        ("Tech Inspector Drawer:", "Live score breakdown, audit timeline, system info, JSON export."),
        ("Admin Dashboard (#/admin):", "KPI tiles, 7-day stacked chart, signal quality, filterable session drawer."),
    ], font_sz=16, space_after=14)

    # --- Slide 18: Results - Tests & Performance ---
    s18 = new_slide("Testing & Results: Verification & Latency", "Automated test suite, build checks, and observed timings", 18)
    add_card(s18, 0.55, 1.35, 5.9, 5.4, "Automated Verification", [
        ("Backend Suite:", "41 / 41 pytest tests passing (decision, call, sessions API)."),
        ("Frontend Checks:", "tsc -b && vite build (0 errors); oxlint (0 warnings, 0 errors)."),
        ("Privacy Tests:", "Asserted zero secret-string leakage in responses and audit events."),
    ], font_sz=14.5)
    add_card(s18, 6.85, 1.35, 5.9, 5.4, "Observed Performance", [
        ("Whisper base.en:", "~0.6–0.7 s per answer on CPU after ~56 s initial load/warm-up."),
        ("Sample E2E Run:", "Approved with trust score ~92.8; OCR confidence 0.98."),
        ("API Resilience:", "Gemini free-tier HTTP 503 handled cleanly via model fallback."),
    ], font_sz=14.5)

    # --- Slide 19: Results - Applicant Screenshots (1-4) ---
    s19 = new_slide("Results: Applicant Flow Screenshots (Steps 1–3)", "Captured browser screens from a complete verification run", 19)
    add_screenshot_placeholder(s19, 0.55, 1.35, 5.95, 2.65, "Landing Screen", "docs/report/screenshots/landing.png")
    add_screenshot_placeholder(s19, 6.8, 1.35, 5.95, 2.65, "Document Upload & OCR Result", "docs/report/screenshots/document.png")
    add_screenshot_placeholder(s19, 0.55, 4.2, 5.95, 2.65, "Selfie Capture & Face Result", "docs/report/screenshots/selfie.png")
    add_screenshot_placeholder(s19, 6.8, 4.2, 5.95, 2.65, "Voice Enrolment & Verification", "docs/report/screenshots/voice.png")

    # --- Slide 20: Results - Call, Decision & Admin Screenshots ---
    s20 = new_slide("Results: AI Call, Decision & Admin Screenshots", "AI call, decision, inspector and admin console screens", 20)
    add_screenshot_placeholder(s20, 0.55, 1.35, 5.95, 2.65, "AI Verification Call & Summary", "docs/report/screenshots/call.png")
    add_screenshot_placeholder(s20, 6.8, 1.35, 5.95, 2.65, "Final Decision & Breakdown", "docs/report/screenshots/decision.png")
    add_screenshot_placeholder(s20, 0.55, 4.2, 5.95, 2.65, "Technical Inspector Drawer", "docs/report/screenshots/inspector.png")
    add_screenshot_placeholder(s20, 6.8, 4.2, 5.95, 2.65, "Admin Dashboard & Session Drawer", "docs/report/screenshots/admin_dashboard.png")

    # --- Slide 21: Biometric Evaluation Protocol & Limitations ---
    s21 = new_slide("Biometric Evaluation Protocol & Limitations", "Planned benchmark evaluation and honest system boundaries", 21)
    add_table(s21, 0.55, 1.35, 12.2, 1.9, [
        ["Modality", "Pipeline", "Dataset", "Threshold", "FAR", "FRR", "EER"],
        ["Face", "YuNet + SFace (128-d)", "LFW", "0.30", "[TO BE FILLED]", "[TO BE FILLED]", "[TO BE FILLED]"],
        ["Speaker", "ECAPA-TDNN (192-d)", "LibriSpeech", "0.65", "[TO BE FILLED]", "[TO BE FILLED]", "[TO BE FILLED]"],
    ], font_sz=12)
    add_card(s21, 0.55, 3.55, 12.2, 3.25, "Key Limitations", [
        ("No Liveness Capture:", "Frontend does not yet capture blink/head-turn or anti-spoof signals."),
        ("No Document Authenticity:", "Does not verify holograms, MRZ check digits, or Aadhaar QR."),
        ("Cloud & Language:", "Gemini API dependency for OCR; English-only STT; abandoned sessions keep transient PII."),
    ], font_sz=14)

    # --- Slide 22: Conclusion & Future Scope ---
    s22 = new_slide("Conclusion & Future Scope", "Summary of delivered system and next engineering steps", 22)
    add_card(s22, 0.55, 1.35, 5.9, 5.4, "Conclusion", [
        ("Complete Pipeline:", "End-to-end multi-modal KYC built at zero cost."),
        ("Explainable & Auditable:", "Calibrated 0–100 fusion, hard rules, and audit trail."),
        ("Privacy-First:", "No raw media stored; transient PII wiped on finalisation."),
    ], font_sz=15)
    add_card(s22, 6.85, 1.35, 5.9, 5.4, "Future Scope", [
        ("Liveness Detection:", "Add blink/head-turn or passive PAD; enable LIVENESS_REQUIRED."),
        ("Benchmarking:", "Run LFW & LibriSpeech evaluation to calibrate thresholds."),
        ("On-Premises OCR & TTL:", "Local VLM for OCR and scheduled purge of abandoned sessions."),
    ], font_sz=15)

    # --- Slide 23: References & Thank You ---
    s23 = new_slide("References & Thank You", "Key cited works (IEEE format)", 23)
    add_bullets(s23, 0.55, 1.3, 12.2, 3.8, [
        ("[1]", "Reserve Bank of India, Master Direction – Know Your Customer (KYC) Direction, 2016."),
        ("[6]", "Y. Zhong et al., 'SFace: Sigmoid-constrained hypersphere loss,' IEEE Trans. Image Process., 2021."),
        ("[7]", "W. Wu, H. Peng, and S. Yu, 'YuNet: A tiny millisecond-level face detector,' MIR, 2023."),
        ("[10]", "B. Desplanques et al., 'ECAPA-TDNN,' Proc. Interspeech, 2020."),
        ("[13]", "A. Radford et al., 'Robust speech recognition via large-scale weak supervision (Whisper),' ICML, 2023."),
        ("[16]", "Gemini Team, Google, 'Gemini: A family of highly capable multimodal models,' arXiv:2312.11805, 2023."),
    ], font_sz=12.5, space_after=5)
    ty = s23.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.6), Inches(5.35), Inches(8.1), Inches(1.3))
    ty.fill.solid()
    ty.fill.fore_color.rgb = ACCENT
    ty.line.fill.background()
    set_text_tnr(ty, [
        ("Thank You!", 26, True, WHITE),
        ("Questions & Live Demonstration", 15, False, WHITE),
    ], align=PP_ALIGN.CENTER)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
