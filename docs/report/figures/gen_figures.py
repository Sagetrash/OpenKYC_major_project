"""Generates the OpenKYC report diagrams (SVG). Run: python3 gen_figures.py"""
from svglib import *

def tag(s, x, y, text, w=None):
    w = w or tw(text, 13) + 22
    s.rect(x - w / 2, y - 15, w, 22, fill="white", stroke=ACC, sw=1.3, dash="4 3", r=11)
    s.text(x, y, text, 13, fill=ACC, italic=True)

# ---------------------------------------------------------------- 1 architecture
def fig_architecture():
    s = Svg(920, 620)
    # tier 1
    s.rect(20, 44, 230, 546, fill=GREY, stroke=INK); tag(s, 135, 30, "Deployed on Vercel")
    s.text(135, 66, "Tier 1: Browser client", 15, bold=True)
    items = [(82, 50, ["React 19 SPA", "TypeScript, Vite, Tailwind"]),
             (145, 70, ["Five-step wizard", "1 Document, 2 Selfie, 3 Voice,", "4 AI call, 5 Decision"]),
             (228, 50, ["Admin dashboard", "(#/admin, X-Admin-Key)"]),
             (291, 60, ["Web Audio API", "mic to 16 kHz mono WAV"]),
             (364, 60, ["speechSynthesis", "agent voice for questions"]),
             (437, 60, ["Silence detector (VAD)", "RMS energy, 1.5 s of quiet"]),
             (510, 56, ["lib/api.ts (apiFetch)", "REST client, env-based API URL"])]
    for y, h, ls in items:
        s.box(35, y, 200, h, ls, 13.5)
    # tier 2
    s.rect(330, 44, 370, 546, fill=GREY, stroke=INK); tag(s, 515, 30, "Hugging Face Spaces (Docker, port 7860)")
    s.text(515, 66, "Tier 2: FastAPI backend (Python 3.13)", 15, bold=True)
    s.box(345, 82, 340, 70, ["API routers  /api/v1", "sessions, documents, face, voice, call", "(thin: validation and HTTP only)"], 13.5, fill="white", stroke=ACC, sw=2)
    s.rect(340, 168, 350, 200, fill="white", dash="5 3")
    s.text(515, 188, "Service layer", 14, bold=True)
    grid = [["ocr_service|OCR and fields", "crop_service|portrait via YuNet", "gemini_client|model fallback"],
            ["face_service|SFace cosine", "voice_service|ECAPA cosine", "stt_service|Whisper"],
            ["call_service|questions, grading", "decision_service|fusion and rules", "session_service|state and audit"]]
    xs = [348, 462, 576]
    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            a, b = cell.split("|")
            s.rect(xs[c], 200 + r * 52, 108, 44, r=5)
            s.text(xs[c] + 54, 200 + r * 52 + 19, a, 12.5, bold=True, check=104)
            s.text(xs[c] + 54, 200 + r * 52 + 35, b, 11.5, check=104)
    s.rect(340, 380, 350, 130, fill="white", dash="5 3")
    s.text(515, 400, "Local inference (ONNX Runtime, CPU)", 14, bold=True)
    for i, (a, b) in enumerate([("YuNet", "face detection"), ("SFace", "128-d face embedding"), ("ECAPA-TDNN", "192-d speaker embed.")]):
        s.rect(xs[i], 412, 108, 44, r=5)
        s.text(xs[i] + 54, 431, a, 13, bold=True); s.text(xs[i] + 54, 447, b, 11, check=104)
    s.box(348, 464, 336, 36, ["faster-whisper base.en (speech-to-text)"], 13, r=5)
    s.box(345, 526, 340, 50, ["core/config.py (environment settings)", "thresholds, STT, CORS, DATABASE_URL"], 13, dash="5 3")
    # gemini
    s.rect(750, 44, 150, 306, fill=GREY, stroke=INK); tag(s, 825, 30, "Google AI")
    s.text(825, 66, "External API", 15, bold=True)
    s.box(760, 82, 130, 150, ["Google Gemini API", "Document OCR", "(structured JSON)", "Question phrasing", "Free-text judge"], 13, bold_first=True)
    s.box(760, 246, 130, 92, ["Fallback on 429/503", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-flash-latest"], 12, dash="4 3", bold_first=True)
    # db
    s.rect(750, 380, 150, 210, fill=GREY, stroke=INK); tag(s, 825, 366, "Neon (serverless)")
    s.text(825, 402, "Tier 3: Database", 15, bold=True)
    s.box(760, 418, 130, 60, ["SQLAlchemy ORM", "SQLite (dev)", "PostgreSQL (prod)"], 13, bold_first=True)
    s.box(760, 492, 130, 86, ["Tables", "verification_sessions", "audit_events"], 12, bold_first=True)
    # arrows
    s.line([(250, 117), (345, 117)], start=True)
    s.label(290, 98, "HTTPS", 13); s.label(290, 113, "REST", 13, bg=False); 
    s.line([(684, 222), (760, 222)], start=True)
    s.label(722, 214, "HTTPS", 12)
    s.line([(684, 326), (722, 326), (722, 448), (760, 448)], start=True)
    s.label(722, 392, "SQL", 12)
    s.save("fig_architecture.svg", "Three-tier architecture of OpenKYC")

# ---------------------------------------------------------------- 2 use case
def fig_usecase():
    s = Svg(900, 760)
    s.rect(170, 20, 560, 724, fill="white", r=4)
    s.text(450, 46, "OpenKYC verification platform", 16, bold=True)
    s.actor(80, 290, ["Applicant"])
    s.actor(820, 300, ["Gemini API", "(secondary)"])
    s.actor(820, 580, ["Compliance", "Admin"])
    uc = {}
    def U(k, x, y, ls, rx=108, ry=26):
        s.ellipse(x, y, rx, ry, ls, 14); uc[k] = (x, y, rx, ry)
    U("start", 300, 90, "Start verification")
    U("doc", 300, 160, "Upload ID document")
    U("selfie", 300, 230, "Capture selfie")
    U("voice", 300, 300, "Enroll & verify voice")
    U("call", 300, 385, "Take AI verification call")
    U("dec", 300, 480, "View decision")
    U("rep", 300, 550, "Download report")
    R = dict(rx=100, ry=24)
    U("ext", 590, 160, ["Extract document", "fields (OCR)"], 100, 28)
    U("face", 590, 230, "Match face", **R)
    U("spk", 590, 300, "Match speaker", **R)
    U("stt", 590, 350, "Transcribe answer", **R)
    U("phr", 590, 415, ["Phrase questions &", "judge free text"], 100, 28)
    U("comp", 590, 480, "Compute decision", **R)
    U("dash", 590, 575, "View dashboard", **R)
    U("filt", 590, 640, "Filter sessions", **R)
    U("insp", 590, 706, ["Inspect session &", "audit trail"], 100, 28)
    # actor associations (solid)
    for k in ["start", "doc", "selfie", "voice", "call", "dec", "rep"]:
        x, y, rx, ry = uc[k]
        s.line([(96, 317), (x - rx, y)], arrow=False)
    for k in ["dash", "filt", "insp"]:
        x, y, rx, ry = uc[k]
        s.line([(804, 607), (x + rx, y)], arrow=False)
    s.line([(806, 327), (690, 160)], arrow=False)
    s.line([(806, 333), (690, 415)], arrow=False)
    # include / extend (dashed, open arrowhead)
    def rel(a, b, label, t=0.5, dx=0, dy=-6):
        xa, ya, rxa, rya = uc[a]; xb, yb, rxb, ryb = uc[b]
        p, q = (xa + rxa, ya), (xb - rxb, yb)
        s.line([p, q], dash="6 4", marker="open")
        s.label(p[0] + (q[0] - p[0]) * t + dx, p[1] + (q[1] - p[1]) * t + dy, label, 12, italic=True)
    rel("doc", "ext", "«include»")
    rel("selfie", "face", "«include»")
    rel("voice", "spk", "«include»")
    rel("call", "spk", "«include»", t=0.72, dy=0)
    rel("call", "stt", "«include»", t=0.72, dy=4)
    rel("call", "phr", "«include»", t=0.72, dy=4)
    rel("dec", "comp", "«include»")
    # extends (vertical chain, admin)
    for a, b in [("filt", "dash"), ("insp", "filt")]:
        xa, ya, _, rya = uc[a]; xb, yb, _, ryb = uc[b]
        s.line([(xa, ya - rya), (xb, yb + ryb)], dash="6 4", marker="open")
        s.label(xa + 52, (ya - rya + yb + ryb) / 2 + 4, "«extend»", 12, italic=True)
    s.save("fig_usecase.svg", "Use-case diagram")

# ---------------------------------------------------------------- 3 activity
def fig_activity():
    CX, BW = 310, 350
    s = Svg(900, 1330)
    y = 18
    s.add(f'<circle cx="{CX}" cy="{y+9}" r="9" fill="{INK}"/>')
    y += 18
    def gap(n=18):
        nonlocal y
        s.line([(CX, y), (CX, y + n)]); y += n
    def act(ls, h=None, sz=13.5):
        nonlocal y
        h = h or (len(ls) * 16.5 + 10)
        s.box(CX - BW / 2, y, BW, h, ls, sz, r=10)
        c = y + h / 2; y += h; return c
    def dec(ls, w=260, h=54):
        nonlocal y
        c = y + h / 2; s.diamond(CX, c, w, h, ls, 13); y += h; return c
    def side(cy, ls, back_to, label="No", w=220):
        bx = 620
        s.line([(CX + 130, cy), (bx, cy)])
        s.label(CX + 150, cy - 6, label, 12, italic=True)
        h = len(ls) * 17 + 14
        s.box(bx, cy - h / 2, w, h, ls, 13, r=10)
        s.line([(bx + w / 2, cy - h / 2), (bx + w / 2, back_to), (CX + BW / 2, back_to)])
    gap(); c_a = act(["Open app; start session", "POST /sessions"]); gap()
    c_b = act(["Upload ID image", "POST /documents/upload"]); gap()
    c = dec(["Document", "readable?"]); side(c, ["Show error;", "retry with a clearer image"], c_b)
    s.label(CX + 24, y + 11, "Yes", 12, italic=True, ); gap(20)
    act(["Gemini OCR extracts fields; YuNet crops portrait;", "identity held as transient data"], 40); gap()
    c_e = act(["Capture selfie", "POST /face/verify"]); gap()
    c = dec(["Face detected", "in selfie?"]); side(c, ["Prompt to retake selfie"], c_e)
    s.label(CX + 24, y + 11, "Yes", 12, italic=True); gap(20)
    act(["SFace 128-d embeddings; cosine similarity", "stored as face_similarity"], 40); gap()
    c_g = act(["Record enrolment and verification clips", "POST /voice/verify"], 40); gap()
    c = dec(["Audio length", "at least 1 s?"]); side(c, ["Prompt to re-record the clip"], c_g)
    s.label(CX + 24, y + 11, "Yes", 12, italic=True); gap(20)
    act(["ECAPA-TDNN 192-d embeddings; cosine similarity;", "embedding kept transiently"], 40); gap()
    act(["Build questions from ID fields; Gemini phrases them", "POST /call/start"], 40); gap()
    c_j = act(["Speak question; record answer (silence ends it)", "POST /call/answer: Whisper, grade, speaker check"], 40); gap()
    c = dec(["All questions", "answered and graded?"], w=270); side(c, ["Next question"], c_j)
    s.label(CX + 24, y + 11, "Yes", 12, italic=True); gap(20)
    act(["Score the call", "POST /call/complete"]); gap()
    act(["Finalize session: normalise and fuse scores", "POST /sessions/{id}/finalize"], 40); gap()
    c5 = dec(["Hard-reject rule hit?", "(expired, mismatch, liveness)"], w=340, h=60)
    s.label(CX + 24, y + 11, "No", 12, italic=True); gap(20)
    c6 = dec(["Weighted score", "band (caps applied)"], w=250, h=58)
    ytop = y + 50
    # outcomes
    ow, oh = 150, 40
    outs = [(100, "Approved", "score ≥ 75"), (CX, "Manual review", "50 ≤ score < 75"), (580, "Rejected", "score < 50 or hard rule")]
    for cx, name, sub in outs:
        s.rect(cx - ow / 2, ytop, ow, oh + 8, fill="white", stroke=ACC if name == "Approved" else INK, sw=2.2, r=10)
        s.text(cx, ytop + 20, name, 15, bold=True); s.text(cx, ytop + 38, sub, 11.5, check=ow - 8)
    s.line([(CX - 125, c6), (100, c6), (100, ytop)])
    s.label(200, c6 - 6, "≥ 75", 12, italic=True)
    s.line([(CX, y), (CX, ytop)]); s.label(CX + 40, y + 24, "50 to 75", 12, italic=True)
    s.line([(CX + 125, c6), (580, c6), (580, ytop)]); s.label(450, c6 - 6, "< 50", 12, italic=True)
    s.line([(CX + 170, c5), (760, c5), (760, ytop + 24), (580 + ow / 2, ytop + 24)])
    s.label(CX + 215, c5 - 6, "Yes", 12, italic=True)
    ybus = ytop + oh + 8 + 24
    for cx, *_ in outs:
        s.line([(cx, ytop + oh + 8), (cx, ybus)], arrow=False)
    s.line([(100, ybus), (580, ybus)], arrow=False)
    yb = ybus + 24
    s.line([(CX, ybus), (CX, yb)])
    s.box(CX - 175, yb, 350, 42, ["Erase transient PII (identity, voice embedding,", "call state); persist scores, decision, audit trail"], 13, r=10, stroke=ACC, sw=2)
    ye = yb + 42
    s.line([(CX, ye), (CX, ye + 24)])
    cy = ye + 24 + 11
    s.add(f'<circle cx="{CX}" cy="{cy}" r="11" fill="white" stroke="{INK}" stroke-width="1.5"/><circle cx="{CX}" cy="{cy}" r="6.5" fill="{INK}"/>')
    s.h = cy + 20
    s.save("fig_activity.svg", "Activity diagram")

# ---------------------------------------------------------------- sequence helper
def sequence(fname, title, parts, msgs, acts, frames=(), W=940, x0=70, dx=114, hw=100, step=34, note=None):
    top = 20; hh = 46; y0 = top + hh + 36
    H = y0 + len(msgs) * step + 40 + (30 if note else 0)
    s = Svg(W, H)
    X = [x0 + i * dx for i in range(len(parts))]
    Y = lambda i: y0 + i * step
    for x, p in zip(X, parts):
        s.line([(x, top + hh), (x, H - 30 - (30 if note else 0))], arrow=False, dash="5 4", stroke="#777777", sw=1.2)
        s.box(x - hw / 2, top, hw, hh, p, 12.5, fill=GREY, bold_first=False, r=4)
    for k, a, b in acts:  # activation bars
        s.rect(X[k] - 5, Y(a) - 6, 10, Y(b) - Y(a) + 12, fill="#DDDDDD", sw=1.2, r=0)
    for (i0, i1, label, ka, kb) in frames:
        s.rect(X[ka] - 100, Y(i0) - 28, X[kb] - X[ka] + 140, Y(i1) - Y(i0) + 42, fill="none", stroke=ACC, sw=1.3, dash="6 3", r=0)
        head, cond = label.split("|")
        s.text(X[ka] - 94, Y(i0) - 12, head, 12, anchor="start", fill=ACC, italic=True)
        s.text(X[kb] + 36, Y(i1) + 11, cond, 11.5, anchor="end", fill=ACC, italic=True)
    for i, m in enumerate(msgs):
        y = Y(i); kind = m[0]
        if kind == "self":
            a = X[m[1]] + 5
            s.line([(a, y - 8), (a + 26, y - 8), (a + 26, y + 6), (a, y + 6)])
            s.text(a + 32, y, m[2], 12.5, anchor="start")
            continue
        a, b = X[m[1]], X[m[2]]
        sg = 1 if b > a else -1
        pa, pb = a + sg * 5, b - sg * 5
        if kind == "call":
            s.line([(pa, y), (pb, y)])
        else:
            s.line([(pa, y), (pb, y)], dash="6 4", marker="open")
        txt = m[3]
        cx = (pa + pb) / 2
        wd = tw(txt, 12.5) + 8
        if wd > abs(pb - pa) - 8 and abs(pb - pa) < 260:
            lx = min(pa, pb) + 12
            if lx + wd > W - 6:
                s.label(max(pa, pb) - 12, y - 5, txt, 12.5, anchor="end")
            else:
                s.label(lx, y - 5, txt, 12.5, anchor="start")
        else:
            s.label(cx, y - 5, txt, 12.5)
    if note:
        s.text(W / 2, H - 14, note, 12.5, italic=True)
    s.save(fname, title)

def fig_sequence_document():
    P = [["User"], ["React SPA", "(DocumentStep)"], ["Router", "POST /upload"], ["OCR service", "ocr_service"], ["Gemini API", ""], ["Crop service", "crop_service"], ["Session service", "session_service"], ["Database", ""]]
    P[4] = ["Gemini API"]; P[7] = ["Database"]
    U, S, R, O, G, C, SS, D = range(8)
    M = [("call", U, S, "select / drop ID image"),
         ("call", S, R, "POST file, session_id (multipart)"),
         ("self", R, "check content-type is image/*"),
         ("call", R, SS, "get_open_session(id)"),
         ("call", SS, D, "SELECT session"),
         ("ret", D, SS, "row"),
         ("ret", SS, R, "open session"),
         ("call", R, O, "extract_document_data(image)"),
         ("call", O, G, "generate_content(image, JSON schema)"),
         ("ret", G, O, "429 / 503 overloaded"),
         ("self", O, "retry: gemini-2.5-flash, gemini-flash-latest"),
         ("call", O, G, "generate_content (next model)"),
         ("ret", G, O, "structured JSON fields"),
         ("ret", O, R, "type, country, dates, confidence"),
         ("call", R, C, "crop_face_from_document(image)"),
         ("self", C, "YuNet face detection; crop portrait"),
         ("ret", C, R, "portrait (base64) or none"),
         ("call", R, SS, "record_document(fields, portrait_found)"),
         ("call", SS, D, "UPDATE session; INSERT audit"),
         ("ret", D, SS, "commit ok"),
         ("ret", R, S, "200 {success, data, portrait_base64}"),
         ("ret", S, U, "show extracted fields and portrait")]
    A = [(S, 1, 20), (R, 1, 20), (SS, 3, 6), (D, 4, 5), (O, 7, 13), (G, 8, 9), (G, 11, 12), (C, 14, 16), (SS, 17, 19), (D, 18, 19)]
    sequence("fig_sequence_document.svg", "Sequence diagram: document upload", P, M, A,
             note="If OCR returns nothing, the router logs document_failed and replies success=false.")

def fig_sequence_call():
    P = [["User"], ["React SPA", "(CallStep)"], ["Browser APIs", "speech / audio"], ["Router", "/call/answer"], ["STT", "faster-whisper"], ["Grader", "call_service"], ["Gemini API"], ["Voice service", "ECAPA-TDNN"], ["Session +", "audit (DB)"]]
    U, S, B, R, T, Gr, Ge, V, D = range(9)
    M = [("call", S, B, "speechSynthesis.speak(question)"),
         ("call", B, U, "agent speaks the question"),
         ("ret", B, S, "onend"),
         ("call", S, B, "getUserMedia; start recording"),
         ("call", U, B, "speaks the answer"),
         ("ret", B, S, "silence 1.5 s (VAD onSilence)"),
         ("self", S, "encode PCM to 16 kHz WAV"),
         ("call", S, R, "POST audio, session_id, question_id"),
         ("call", R, D, "load question and expected answer"),
         ("ret", D, R, "transient_call_state"),
         ("call", R, T, "transcribe_wav_bytes(wav)"),
         ("ret", T, R, "heard text"),
         ("call", R, Gr, "grade_answer(kind, heard)"),
         ("self", Gr, "deterministic checks first"),
         ("call", Gr, Ge, "judge <answer>heard</answer>"),
         ("ret", Ge, Gr, "verdict"),
         ("ret", Gr, R, "correct / incorrect"),
         ("call", R, V, "similarity_to_embedding(wav, enrolled)"),
         ("ret", V, R, "cosine similarity"),
         ("call", R, D, "store answer; log call_answer event"),
         ("ret", R, S, "200 {correct, voice_similarity, heard}"),
         ("ret", S, U, "feedback; next question")]
    A = [(S, 7, 20), (R, 7, 20), (D, 8, 9), (T, 10, 11), (Gr, 12, 16), (V, 17, 18), (D, 19, 19), (Ge, 14, 15)]
    sequence("fig_sequence_call.svg", "Sequence diagram: AI call answer", P, M, A,
             frames=[(14, 15, "opt|[free-text kinds: country, doctype]", 5, 6)], W=960, x0=62, dx=104, hw=96,
             note="Transcripts and expected answers are never logged or stored in audit events.")

# ---------------------------------------------------------------- DFD helpers (Yourdon / DeMarco)
import math
def circ_x(cx, cy, r, y, side):
    dx = math.sqrt(max(r * r - (y - cy) ** 2, 0))
    return cx + side * dx

def process(s, cx, cy, r, num, name):
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="white" stroke="{INK}" stroke-width="1.5"/>')
    s.text(cx, cy - 12 if len(name) > 1 else cy - 6, num, 14, bold=True)
    for k, l in enumerate(name):
        s.text(cx, cy + 6 + k * 14 if len(name) > 1 else cy + 11, l, 12.5, check=2 * r - 10)

def entity(s, x, y, w, h, ls):
    s.rect(x, y, w, h, fill=GREY, r=2)
    s.lines(x + w / 2, y + h / 2, ls, 14, check=w - 8)

def store(s, x, y, w, h, tag, name):
    s.line([(x, y), (x + w, y)], arrow=False, sw=2); s.line([(x, y + h), (x + w, y + h)], arrow=False, sw=2)
    return

def fig_dfd0():
    s = Svg(900, 520)
    cx, cy, r = 450, 285, 118
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="white" stroke="{INK}" stroke-width="2"/>')
    s.text(cx, cy - 22, "0", 16, bold=True)
    for k, l in enumerate(["OpenKYC", "multi-modal identity", "verification system"]):
        s.text(cx, cy + 2 + k * 18, l, 14.5)
    entity(s, 20, 245, 130, 80, ["Applicant"])
    entity(s, 750, 245, 130, 80, ["Compliance", "Admin"])
    entity(s, 385, 20, 130, 54, ["Google Gemini", "API"])
    # applicant flows
    ya, yb = 265, 305
    xa = circ_x(cx, cy, r, ya, -1); xb = circ_x(cx, cy, r, yb, -1)
    s.line([(150, ya), (xa, ya)]); s.line([(xb, yb), (150, yb)])
    s.lines(240, ya - 24, ["ID image, selfie,", "voice samples, answers"], 12.5)
    s.lines(240, yb + 26, ["Extracted fields, scores,", "call questions, decision"], 12.5)
    xa = circ_x(cx, cy, r, ya, 1); xb = circ_x(cx, cy, r, yb, 1)
    s.line([(750, ya), (xa, ya)]); s.line([(xb, yb), (750, yb)])
    s.lines(660, ya - 24, ["Admin key,", "session filters"], 12.5)
    s.lines(660, yb + 26, ["Session list, statistics,", "audit trail"], 12.5)
    # gemini flows (vertical)
    x1, x2 = 425, 475
    y1 = cy - math.sqrt(r * r - (x1 - cx) ** 2); y2 = cy - math.sqrt(r * r - (x2 - cx) ** 2)
    s.line([(x1, 74), (x1, y1)]); s.line([(x2, y2), (x2, 74)])
    s.lines(x1 - 8, 118, ["ID image (OCR),", "question prompt,", "answer to judge"], 12.5, anchor="end")
    s.lines(x2 + 8, 118, ["Structured fields,", "phrased questions,", "verdict"], 12.5, anchor="start")
    s.text(450, 500, "Raw images and audio are processed in memory only and never persisted.", 13, italic=True)
    s.save("fig_dfd0.svg", "DFD level 0")

def fig_dfd1():
    s = Svg(1160, 740)
    PX, rr = 300, 48
    rows = {"1": 180, "2": 300, "3": 420, "4": 540}
    names = {"1": ("1.0", ["Document", "processing"]), "2": ("2.0", ["Face", "verification"]),
             "3": ("3.0", ["Voice", "verification"]), "4": ("4.0", ["AI call"])}
    entity(s, 20, 100, 90, 500, ["Applicant"])
    entity(s, 250, 40, 100, 40, ["Gemini API"]); entity(s, 250, 650, 100, 40, ["Gemini API"])
    entity(s, 930, 650, 160, 44, ["Compliance Admin"])
    for k, (num, nm) in names.items():
        process(s, PX, rows[k], rr, num, nm)
    process(s, 800, 340, rr, "5.0", ["Decision", "engine"])
    process(s, 1010, 520, rr, "6.0", ["Administration"])
    # D1 (tall store) and D2
    s.line([(470, 100), (670, 100)], arrow=False, sw=2.4); s.line([(470, 600), (670, 600)], arrow=False, sw=2.4)
    s.text(570, 124, "D1  Verification sessions", 14, bold=True, check=196)
    s.text(570, 144, "(verification_sessions)", 12.5)
    s.rect(480, 160, 180, 190, fill="white", r=4)
    s.text(570, 180, "PERMANENT", 12.5, bold=True, fill=ACC)
    for k, l in enumerate(["document type, country", "document confidence", "face / voice similarity", "call score and summary", "final score, decision,", "reasons, score breakdown"]):
        s.text(570, 200 + k * 20, l, 12.5, check=170)
    s.rect(480, 366, 180, 150, fill="white", dash="5 3", r=4)
    s.text(570, 386, "TRANSIENT (erased", 12.5, bold=True, fill=ACC); s.text(570, 401, "at finalize)", 12.5, bold=True, fill=ACC)
    for k, l in enumerate(["transient_identity", "transient_voice_embedding", "transient_call_state"]):
        s.text(570, 428 + k * 22, l, 12, check=170)
    s.line([(470, 680), (820, 680)], arrow=False, sw=2.4); s.line([(470, 720), (820, 720)], arrow=False, sw=2.4)
    s.text(645, 700, "D2  Audit events (audit_events)", 14, bold=True)
    # applicant flows
    app = {"1": ("ID image", "fields, portrait"), "2": ("selfie, ID portrait", "face score"),
           "3": ("voice clips", "voice score"), "4": ("spoken answers", "questions, feedback")}
    for k, (a, b) in app.items():
        cy = rows[k]; yi, yo = cy - 14, cy + 14
        s.line([(110, yi), (circ_x(PX, cy, rr, yi, -1), yi)]); s.line([(circ_x(PX, cy, rr, yo, -1), yo), (110, yo)])
        s.label(178, yi - 5, a, 12, bg=False); s.label(178, yo + 14, b, 12, bg=False)
    # gemini
    s.line([(282, 80), (282, 180 - math.sqrt(rr * rr - 18 ** 2))]); s.line([(318, 180 - math.sqrt(rr * rr - 18 ** 2)), (318, 80)])
    s.text(274, 110, "ID image", 12, anchor="end"); s.text(326, 110, "JSON fields", 12, anchor="start")
    y4 = 540 + math.sqrt(rr * rr - 18 ** 2)
    s.line([(282, y4), (282, 650)]); s.line([(318, 650), (318, y4)])
    s.text(274, 622, "prompt,", 12, anchor="end"); s.text(274, 636, "<answer>", 12, anchor="end")
    s.text(326, 622, "text,", 12, anchor="start"); s.text(326, 636, "verdict", 12, anchor="start")
    # D1 flows
    d1 = {"1": "fields, score", "2": "face score", "3": "score, embedding"}
    for k, lab in d1.items():
        cy = rows[k] - 6
        s.line([(circ_x(PX, rows[k], rr, cy, 1), cy), (470, cy)])
        s.text(376, cy - 5, lab, 11.5, anchor="start", check=94)
    cy = 534
    s.line([(circ_x(PX, 540, rr, cy, 1), cy), (470, cy)], start=True)
    s.text(376, cy - 19, "read identity,", 11.5, anchor="start"); s.text(376, cy - 6, "write score", 11.5, anchor="start")
    # audit bus (dashed): every process logs events to D2
    bx = 366
    for k in rows:
        yy = rows[k] + 30
        s.line([(circ_x(PX, rows[k], rr, yy, 1), yy), (bx, yy)], arrow=False, dash="3 3", sw=1.2)
    s.line([(bx, rows["1"] + 30), (bx, 680), (470, 680)], dash="3 3", sw=1.2)
    s.text(376, 673, "audit events", 11.5, anchor="start", italic=True)
    # 5.0
    s.line([(670, 340), (800 - rr, 340)], start=True)
    s.text(704, 322, "scores in,", 12); s.text(704, 336, "", 12)
    s.text(704, 362, "decision out", 12)
    s.line([(800, 292), (800, 22), (65, 22), (65, 100)])
    s.label(430, 27, "decision, final score, reasons", 12.5)
    s.line([(800, 388), (800, 680)])
    s.text(808, 640, "audit", 12, anchor="start")
    # 6.0
    s.line([(670, 505), (circ_x(1010, 520, rr, 505, -1), 505)], start=True)
    s.text(690, 498, "sessions, stats", 12, anchor="start")
    s.line([(820, 700), (850, 700), (850, 545), (circ_x(1010, 520, rr, 545, -1), 545)])
    s.text(858, 620, "audit trail", 12, anchor="start")
    s.line([(990, 650), (990, 568)]); s.line([(1030, 568), (1030, 650)])
    s.text(982, 610, "filters,", 12, anchor="end"); s.text(982, 624, "admin key", 12, anchor="end")
    s.text(1038, 604, "session list,", 12, anchor="start"); s.text(1038, 618, "stats, audit", 12, anchor="start"); s.text(1038, 632, "trail", 12, anchor="start")
    s.save("fig_dfd1.svg", "DFD level 1")

# ---------------------------------------------------------------- 8 ER (crow's foot)
def table(s, x, y, w, name, groups, rh=19, gh=22):
    """groups: list of (title or None, [(col, type, key)]). Returns dict col-> row centre y and bottom y."""
    pos = {}
    cy = y
    th = 32
    # header
    s.rect(x, y, w, th, fill=INK, stroke=INK, r=4)
    s.text(x + w / 2, y + 21, name, 16, bold=True, fill="white")
    cy = y + th
    body_top = cy
    total = sum((gh if g else 0) + len(c) * rh for g, c in groups) + 6
    s.rect(x, body_top - 2, w, total + 2, fill="white", r=0)
    cy += 4
    for g, cols in groups:
        if g:
            acc = g.startswith("Transient")
            s.add(f'<rect x="{x+1}" y="{cy}" width="{w-2}" height="{gh-2}" fill="{"#E8EAF6" if acc else "#EEEEEE"}"/>')
            s.text(x + 10, cy + 15, g, 12.5, anchor="start", bold=True, italic=True, fill=ACC if acc else INK)
            cy += gh
        for col, typ, key in cols:
            if key:
                s.text(x + 10, cy + 14, key, 11.5, anchor="start", bold=True, fill=ACC)
            s.text(x + 42, cy + 14, col, 13.5, anchor="start")
            s.text(x + w - 10, cy + 14, typ, 12.5, anchor="end", italic=True, fill="#555555")
            pos[col] = cy + rh / 2
            cy += rh
    s.rect(x, y, w, cy + 4 - y, fill="none", sw=1.8, r=4)
    return pos, cy + 4

def fig_er():
    s = Svg(960, 800)
    sess = [("Identifiers and timestamps", [("id", "String(36)", "PK"), ("created_at", "UTCDateTime", ""), ("updated_at", "UTCDateTime", ""), ("status  (indexed)", "String(20)", "")]),
            ("Document (non-identifying)", [("document_type", "String(64)", ""), ("issuing_country", "String(64)", ""), ("document_confidence", "Float", ""), ("document_fields_found", "Integer", ""), ("document_expired", "Boolean", ""), ("portrait_found", "Boolean", "")]),
            ("Face", [("face_similarity", "Float", ""), ("face_match", "Boolean", "")]),
            ("Liveness", [("liveness_score", "Float", ""), ("liveness_passed", "Boolean", "")]),
            ("Voice", [("voice_similarity", "Float", ""), ("voice_match", "Boolean", "")]),
            ("AI call", [("call_score", "Float", ""), ("call_voice_similarity", "Float", ""), ("call_summary", "JSON", "")]),
            ("Decision", [("final_score", "Float", ""), ("decision", "String(20)", ""), ("decision_reasons", "JSON", ""), ("score_breakdown", "JSON", ""), ("finalized_at", "UTCDateTime", "")]),
            ("Transient PII (set to NULL at finalize)", [("transient_identity", "JSON", ""), ("transient_voice_embedding", "JSON", ""), ("transient_call_state", "JSON", "")])]
    pos1, b1 = table(s, 30, 20, 440, "verification_sessions", sess)
    audit = [(None, [("id", "Integer (auto)", "PK"), ("session_id", "String(36)", "FK"), ("created_at", "UTCDateTime", ""), ("event_type", "String(48)", ""), ("detail", "JSON", "")])]
    ty = pos1["id"] - 32 - 4 - 9.5 - 0  # align FK row with PK row
    # audit: FK row is second column; align its centre with PK row of sessions
    ay = pos1["id"] - (32 + 4 + 19 * 1.5)
    pos2, b2 = table(s, 650, ay, 290, "audit_events", audit)
    yl = pos1["id"]
    # relationship line from sessions.id (right edge) to audit_events.session_id (left edge)
    xa, xb = 470, 650
    s.line([(xa, yl), (xb - 22, yl)], arrow=False, sw=1.6)
    # "one and only one" bars at sessions end
    for dxx in (12, 20):
        s.line([(xa + dxx, yl - 8), (xa + dxx, yl + 8)], arrow=False, sw=1.6)
    # crow's foot at audit end
    s.line([(xb - 22, yl), (xb, yl - 9)], arrow=False, sw=1.6); s.line([(xb - 22, yl), (xb, yl + 9)], arrow=False, sw=1.6)
    s.line([(xb - 22, yl), (xb, yl)], arrow=False, sw=1.6)
    s.line([(xb - 30, yl - 8), (xb - 30, yl + 8)], arrow=False, sw=1.6)
    s.text(496, yl + 22, "1", 13); s.text(622, yl + 22, "N", 13)
    s.lines(560, yl - 34, ["has events", "(ON DELETE CASCADE)"], 11.5)
    # notes
    ny = b2 + 40
    s.rect(650, ny, 290, 190, fill="white", dash="5 3", r=6)
    s.text(795, ny + 22, "event_type values", 13.5, bold=True)
    for k, l in enumerate(["session_created", "document_processed / document_failed", "face_verified", "voice_verified", "call_started / call_answer", "call_completed", "session_finalized"]):
        s.text(668, ny + 46 + k * 20, l, 13, anchor="start", check=260)
    s.lines(795, ny + 218, ["detail holds scores only:", "no transcripts or expected answers"], 12.5, anchor="middle")
    s.h = b1 + 24
    s.save("fig_er.svg", "ER diagram")

# ---------------------------------------------------------------- 9 decision flow
def fig_decision_flow():
    s = Svg(940, 740)
    s.text(470, 28, "Decision Engine: Normalisation, Weighted Fusion, Bands, and Hard Rules", 15.5, bold=True)

    # 1. Input signals & normalisation (5 columns)
    s.rect(20, 46, 900, 152, fill=GREY, stroke=INK, r=6)
    s.text(470, 66, "Step 1: Per-vector normalisation to 0–100 scale", 14, bold=True)
    vecs = [
        ("Document (w = 0.20)", ["100(0.6 c + 0.4 f/5)", "− 15 if no portrait", "clamped to [0, 100]"]),
        ("Face (w = 0.30)", ["Piecewise linear:", "(0.0, 0) -> (0.20, 60)", "-> (0.45, 100)"]),
        ("Voice (w = 0.20)", ["Piecewise linear:", "(0.30, 0) -> (0.65, 60)", "-> (0.85, 100)"]),
        ("AI Call (w = 0.20)", ["0.7 q + 0.3 g_voice(v̄)", "(or q if no call audio)", "clamped to [0, 100]"]),
        ("Liveness (w = 0.10)", ["Direct score [0, 100]", "Optional unless", "LIVENESS_REQUIRED"]),
    ]
    bw = 166
    gap = 11
    x0 = 33
    for i, (title, lines) in enumerate(vecs):
        bx = x0 + i * (bw + gap)
        s.box(bx, 80, bw, 104, [title] + lines, size=12, bold_first=True, fill="white", stroke=INK)

    # Arrow down to Fusion
    s.line([(470, 198), (470, 228)])

    # 2. Weighted fusion
    s.box(170, 228, 600, 76, [
        "Step 2: Weighted fusion over completed steps P",
        "Drop missing steps; renormalise w̃_k = w_k / Σ_{j∈P} w_j",
        "S = round(Σ_{k∈P} w̃_k · s_k, 2)   (if P = ∅: Rejected, S = 0)"
    ], size=13, bold_first=True, fill="white", stroke=ACC, sw=2)

    s.line([(470, 304), (470, 334)])

    # 3. Score bands
    s.rect(90, 334, 760, 88, fill=GREY, stroke=INK, r=6)
    s.text(470, 354, "Step 3: Score band assignment", 14, bold=True)
    s.box(112, 366, 220, 44, ["Approved", "S >= 75.0"], size=12.5, bold_first=True, fill="white", stroke=INK)
    s.box(360, 366, 220, 44, ["Manual Review", "50.0 <= S < 75.0"], size=12.5, bold_first=True, fill="white", stroke=INK)
    s.box(608, 366, 220, 44, ["Rejected", "S < 50.0"], size=12.5, bold_first=True, fill="white", stroke=INK)

    s.line([(470, 422), (470, 452)])

    # 4. Hard rules (stricter only)
    s.rect(40, 452, 860, 174, fill="white", stroke=INK, dash="5 3", sw=1.6, r=6)
    s.text(470, 474, "Step 4: Hard rules (can only make outcome stricter)", 14, bold=True)
    s.box(65, 492, 390, 118, [
        "Immediate Reject overrides",
        "• Document expired (document_expired = True)",
        "• Face non-match (face_match = False)",
        "• Liveness failed (liveness_passed = False)"
    ], size=12.5, bold_first=True, fill=GREY, stroke=INK)
    s.box(485, 492, 390, 118, [
        "Cap at Manual Review overrides",
        "• Missing required step (doc, face, voice, call;",
        "  + liveness if LIVENESS_REQUIRED = true)",
        "• Voice non-match or AI call score < 50"
    ], size=12.5, bold_first=True, fill=GREY, stroke=INK)

    s.line([(470, 626), (470, 656)])

    # 5. Output
    s.box(170, 656, 600, 64, [
        "Step 5: Persist & wipe transient PII",
        "Return (final_score, decision, reasons, breakdown); set transient_* to NULL"
    ], size=13, bold_first=True, fill="white", stroke=ACC, sw=2)

    s.save("fig_decision_flow.svg", "Decision engine flow")

if __name__ == "__main__":
    for f in [fig_architecture, fig_usecase, fig_activity, fig_sequence_document, fig_sequence_call, fig_dfd0, fig_dfd1, fig_er, fig_decision_flow]:
        print(f.__name__); f()
