"""Build OpenKYC_Major_Project_Report.docx from markdown chapters in docs/report/content/."""
from __future__ import annotations

import re
from pathlib import Path

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
FIGURES_DIR = ROOT / "figures"
OUT_DOCX = ROOT / "OpenKYC_Major_Project_Report.docx"

BODY_FONT = "Times New Roman"
CAPTION_FONT = "Garamond"
MONO_FONT = "Courier New"
INK = RGBColor(0x11, 0x11, 0x11)
MUTED = RGBColor(0x55, 0x55, 0x55)

MAX_FIG_W_IN = 4.6
MAX_FIG_H_IN = 4.1
FIG_W_OVERRIDE_IN = {"fig_sequence_document.png": 3.6, "fig_sequence_call.png": 3.6, "fig_decision_flow.png": 4.0}  # per-file width caps (inches) used to pull figures back onto the previous page


# --------------------------------------------------------------------------- XML helpers
def new_numbering_restart(doc) -> int:
    """Create a fresh w:num on the 'List Number' abstract numbering so each list restarts at 1."""
    numbering = doc.part.numbering_part.element
    style_num = doc.styles["List Number"].element.pPr.numPr.numId.val
    abstract_id = next(
        n.find(qn("w:abstractNumId")).get(qn("w:val"))
        for n in numbering.findall(qn("w:num"))
        if n.get(qn("w:numId")) == str(style_num)
    )
    new_id = max(int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))) + 1
    numbering.append(parse_xml(
        f'<w:num {nsdecls("w")} w:numId="{new_id}"><w:abstractNumId w:val="{abstract_id}"/>'
        f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
    ))
    return new_id


def set_num_id(paragraph, num_id: int) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    numPr = pPr.get_or_add_numPr()
    numPr.get_or_add_ilvl().val = 0
    numPr.get_or_add_numId().val = num_id


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="BFBFBF", sz="4") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def prevent_row_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_page_number_field(paragraph, fmt: str = "decimal") -> None:
    run = paragraph.add_run()
    run.font.name = BODY_FONT
    run.font.size = Pt(12)
    fld1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fld2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.extend([fld1, instr, fld2, fld3])


def set_section_page_numbering(section, fmt: str = "decimal", start: int | None = None) -> None:
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    section._sectPr.append(pgNumType)


def add_toc_entries(doc: docx.Document, entries: list[tuple[str, int, str]]) -> None:
    """Render populated TOC entries (title, level, page_label) with dot leaders/right tab."""
    if not entries:
        p = doc.add_paragraph()
        p.add_run("...")
        return
    for title, level, pg in entries:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.22 * (level - 1))
        # Compact spacing so the whole table of contents fits on one page
        p.paragraph_format.space_before = Pt(3 if level == 1 else 0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.tab_stops.add_tab_stop(Inches(5.5), docx.enum.text.WD_TAB_ALIGNMENT.RIGHT, docx.enum.text.WD_TAB_LEADER.DOTS)
        r1 = p.add_run(title)
        r1.font.name = BODY_FONT
        r1.font.size = Pt(12)
        r1.bold = (level == 1)
        r2 = p.add_run(f"\t{pg}")
        r2.font.name = BODY_FONT
        r2.font.size = Pt(12)
        r2.bold = (level == 1)


# --------------------------------------------------------------------------- LaTeX-to-Unicode math
_LATEX_REPLACEMENTS = [
    (r"\\!", ""),
    (r"\\,", " "),
    (r"\\;", " "),
    (r"\\quad", "    "),
    (r"\\qquad", "      "),
    (r"\\cdot", "·"),
    (r"\\times", "×"),
    (r"\\le", "≤"),
    (r"\\ge", "≥"),
    (r"\\approx", "≈"),
    (r"\\in", "∈"),
    (r"\\emptyset", "∅"),
    (r"\\sum", "Σ"),
    (r"\\tau", "τ"),
    (r"\\cos", "cos"),
    (r"\\ln", "ln"),
    (r"\\max", "max"),
    (r"\\min", "min"),
    (r"\\mathrm\{clamp\}", "clamp"),
    (r"\\mathrm\{([^}]*)\}", r"\1"),
    (r"\\text\{([^}]*)\}", r"\1"),
    (r"\\mathbf\{([^}]*)\}", r"\1"),
    (r"\\hat\{\\mathbf\s*([^}]*)\}", r"\1̂"),
    (r"\\hat\{([^}]*)\}", r"\1̂"),
    (r"\\tilde\s*([a-zA-Z])", r"\1̃"),
    (r"\\bar\s*([a-zA-Z])", r"\1̄"),
    (r"\\hat\s*([a-zA-Z])", r"\1̂"),
    (r"\\lVert\s*([^\\]*?)\\rVert", r"‖\1‖"),
    (r"\\mathbb\{R\}\^d", "ℝᵈ"),
    (r"\\mathbb\{R\}\^\{([^}]*)\}", r"ℝ^(\1)"),
    (r"\\mathbb\{R\}", "ℝ"),
    (r"\\dots", "…"),
    (r"\\Big\(", "("),
    (r"\\Big\)", ")"),
    (r"\\big\(", "("),
    (r"\\big\)", ")"),
    (r"\\left", ""),
    (r"\\right", ""),
    (r"\\\[", ""),
    (r"\\\]", ""),
    (r"\\dfrac\{([^}]*)\}\{([^}]*)\}", r"(\1) / (\2)"),
    (r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1) / (\2)"),
]


# ---- inline math -> Word runs
_SYMS = {pat[2:]: rep for pat, rep in _LATEX_REPLACEMENTS if re.fullmatch(r"\\\\[a-zA-Z]+", pat)}
_SYMS.update({"to": "→", "ne": "≠", "neq": "≠", "leq": "≤", "geq": "≥", "pm": "±", "infty": "∞",
              "alpha": "α", "beta": "β", "gamma": "γ", "sigma": "σ", "mu": "μ", "theta": "θ",
              "lambda": "λ", "epsilon": "ε", "delta": "δ", "top": "T", "lvert": "|", "rvert": "|",
              "lVert": "‖", "rVert": "‖", "Vert": "‖"})
_UPRIGHT_FUNCS = {"cos", "ln", "max", "min", "sin", "log", "exp"}
_UPRIGHT_SYMS = {"sum", "in", "le", "ge", "approx", "cdot", "times", "to", "ne", "neq", "leq", "geq", "pm",
                 "infty", "emptyset", "dots", "top", "lvert", "rvert", "lVert", "rVert", "Vert"}
_RELS = set("≤≥≈∈→≠=<>")
_ACCENTS = {"hat": "̂", "tilde": "̃", "bar": "̄"}
_BB = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ"}


def _read_arg(s: str, i: int) -> tuple[str, int]:
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s):
        return "", i
    if s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            if s[j] == "{":
                depth += 1
            elif s[j] == "}":
                depth -= 1
                if depth == 0:
                    return s[i + 1:j], j + 1
            j += 1
        return s[i + 1:], len(s)
    if s[i] == "\\":
        m = re.match(r"\\([a-zA-Z]+|.)", s[i:])
        return m.group(0), i + len(m.group(0))
    return s[i], i + 1


def _plain(segs) -> str:
    return "".join(t for t, *_ in segs)


def _math_parse(s: str, upright: bool = False, bold: bool = False, pos: str = "") -> list:
    """Return segments (text, upright, bold, pos)."""
    out: list = []

    def emit(text: str, up: bool | None = None) -> None:
        if text:
            out.append((text, upright if up is None else (up or upright), bold, pos))

    def space() -> None:
        if out and not out[-1][0].endswith((" ", " ")):
            emit(" ", True)

    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == " ":
            if out and not out[-1][0].endswith(" "):
                emit(" ", True)
            i += 1
        elif c == "{":
            arg, i = _read_arg(s, i)
            out.extend(_math_parse(arg, upright, bold, pos))
        elif c in "_^":
            arg, i = _read_arg(s, i + 1)
            out.extend(_math_parse(arg, upright, bold, "sub" if c == "_" else "sup"))
        elif c == "\\":
            m = re.match(r"\\([a-zA-Z]+|.)", s[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name in ("frac", "dfrac"):
                a, i = _read_arg(s, i)
                b, i = _read_arg(s, i)
                sa, sb = _math_parse(a, upright, bold, pos), _math_parse(b, upright, bold, pos)
                for seg, grp in ((sa, True), (sb, False)):
                    txt = _plain(seg)
                    wrap = len(txt.strip()) > 1 and bool(re.search(r"[+−\-\s,]", txt.strip()))
                    if wrap:
                        emit("(", True)
                    out.extend(seg)
                    if wrap:
                        emit(")", True)
                    if grp:
                        emit("/", True)
            elif name == "sqrt":
                a, i = _read_arg(s, i)
                emit("√(", True)
                out.extend(_math_parse(a, upright, bold, pos))
                emit(")", True)
            elif name in ("mathrm", "text", "operatorname", "mathbf", "mathit"):
                a, i = _read_arg(s, i)
                out.extend(_math_parse(a, name != "mathit" or upright, bold or name == "mathbf", pos))
            elif name == "mathbb":
                a, i = _read_arg(s, i)
                emit("".join(_BB.get(ch, ch) for ch in a), True)
            elif name in _ACCENTS:
                a, i = _read_arg(s, i)
                a = re.sub(r"^\\math(bf|rm)\s*", "", a)
                seg = _math_parse(a, upright, bold, pos)
                if seg:
                    t, u, b, p_ = seg[-1]
                    seg[-1] = (t + _ACCENTS[name] if len(t) == 1 else t, u, b, p_)
                    # accent on single char only; a longer group gets it on its last character
                    if len(t) > 1:
                        seg[-1] = (t[:-1] + t[-1] + _ACCENTS[name], u, b, p_)
                out.extend(seg)
            elif name in ("left", "right"):
                if i < n and s[i] == ".":
                    i += 1
            elif name in ("big", "Big", "bigg", "Bigg"):
                pass
            elif name == ",":
                emit(" ", True)
            elif name in (";", " ", "quad", "qquad", "\\"):
                emit("  " if name in ("quad", "qquad") else " ", True)
            elif name == "!":
                pass
            elif name in _SYMS:
                sym = _SYMS[name]
                if name in _UPRIGHT_FUNCS:
                    emit(sym, True)
                    if i < n and s[i] not in " ({\\_^":
                        pass
                elif sym in _RELS:
                    space(); emit(sym, True); emit(" ", True)
                    while i < n and s[i] == " ":
                        i += 1
                else:
                    emit(sym, name in _UPRIGHT_SYMS)
                    if i < n and s[i] == " " and name not in _UPRIGHT_SYMS:
                        pass
            else:
                emit(name if name.isalpha() else name, True)
        elif c in "=<>" and not pos:
            space(); emit(c, True); emit(" ", True)
            i += 1
            while i < n and s[i] == " ":
                i += 1
        elif c == "-":
            emit("−", True); i += 1
        elif c.isalpha():
            emit(c, False); i += 1
        else:
            emit(c, True); i += 1
    return out


def add_math_runs(p, expr: str, size: float, base_bold: bool = False, base_italic: bool = False,
                  font_name: str = BODY_FONT) -> None:
    segs = _math_parse(expr.strip(), False, base_bold)
    merged: list[list] = []
    for t, up, b, pos in segs:
        if merged and merged[-1][1:] == [up, b, pos]:
            merged[-1][0] += t
        else:
            merged.append([t, up, b, pos])
    # drop leading/trailing plain spaces
    while merged and merged[0][0].strip() == "" and merged[0][3] == "":
        merged.pop(0)
    while merged and merged[-1][0].strip() == "" and merged[-1][3] == "":
        merged.pop()
    for t, up, b, pos in merged:
        r = p.add_run(t)
        r.font.name = font_name
        r.font.size = Pt(size)
        r.italic = (not up) != base_italic
        r.bold = b
        if pos == "sub":
            r.font.subscript = True
        elif pos == "sup":
            r.font.superscript = True


# ---- display math -> matplotlib image
EQ_DIR = FIGURES_DIR / "eq"
EQ_DPI = 300
_EQ_FONT = 12


def _mt(expr: str) -> str:
    """Convert report LaTeX to matplotlib mathtext."""
    s = expr.strip()
    s = s.replace("\\lVert", "\\Vert").replace("\\rVert", "\\Vert")
    s = s.replace("\\dfrac", "\\frac").replace("\\!", "")
    s = s.replace("\\Big(", "\\left(").replace("\\Big)", "\\right)")
    s = re.sub(r"\\\\\[[^\]]*\]", r"\\\\", s)
    s = re.sub(r"\\le(?![a-zA-Z])", r"\\leq", s)
    s = re.sub(r"\\ge(?![a-zA-Z])", r"\\geq", s)
    return s


def _eq_setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib as mpl
    mpl.rcParams["mathtext.fontset"] = "stix"
    mpl.rcParams["font.family"] = "serif"
    mpl.rcParams["font.serif"] = ["STIXGeneral", "DejaVu Serif"]
    import matplotlib.pyplot as plt
    return plt


def _render_eq_simple(expr: str, path: Path) -> None:
    plt = _eq_setup()
    fig = plt.figure(dpi=EQ_DPI)
    fig.text(0, 0, f"${_mt(expr)}$", fontsize=_EQ_FONT)
    fig.savefig(path, dpi=EQ_DPI, bbox_inches="tight", pad_inches=0.04, facecolor="white", transparent=False)
    plt.close(fig)


def _render_eq_cases(lhs: str, rows: list[list[str]], path: Path) -> None:
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    from matplotlib.transforms import IdentityTransform
    plt = _eq_setup()
    fig = plt.figure(dpi=EQ_DPI)
    rend = fig.canvas.get_renderer()
    em = _EQ_FONT * EQ_DPI / 72.0

    from matplotlib.font_manager import FontProperties
    fprops = FontProperties(size=_EQ_FONT)

    def meas(t: str):
        return rend.get_text_width_height_descent(f"${_mt(t)}$", fprops, ismath=True)

    lw, lh, ld = meas(lhs)
    cells = [[meas(c) + (c,) for c in r] for r in rows]
    gap = 0.45 * em
    rowh = [max(c[1] for c in r) for r in cells]
    H = sum(rowh) + gap * (len(rows) - 1)
    bw = 0.55 * em
    col1 = max(r[0][0] for r in cells)
    x_br = lw + 0.3 * em
    x1 = x_br + bw + 0.4 * em
    x2 = x1 + col1 + 2.0 * em
    col2 = max((r[1][0] for r in cells if len(r) > 1), default=0)
    W = x2 + col2
    pad = 0.15 * em
    fig.clf()
    fig.set_size_inches((W + 2 * pad) / EQ_DPI, (H + 2 * pad) / EQ_DPI)
    ident = IdentityTransform()
    fig.text(pad, pad + (H - lh) / 2 + ld, f"${_mt(lhs)}$", fontsize=_EQ_FONT, transform=ident)
    y = pad + H
    for r, rh in zip(cells, rowh):
        y -= rh
        for k, (w, h, d, t) in enumerate(r):
            fig.text(pad + (x1 if k == 0 else x2), y + (rh - h) / 2 + d, f"${_mt(t)}$",
                     fontsize=_EQ_FONT, transform=ident)
        y -= gap
    # brace
    x0, xb = pad + x_br, pad + x_br + bw
    top, bot, mid, r_ = pad + H, pad, pad + H / 2, bw / 2
    xm = (x0 + xb) / 2
    verts = [(xb, top), (xm, top), (xm, top - r_),            # quad to (xm, top-r)
             (xm, mid + r_),                                    # line
             (xm, mid), (x0, mid),                              # quad to tip
             (xm, mid), (xm, mid - r_),                         # quad back
             (xm, bot + r_),                                    # line
             (xm, bot), (xb, bot)]                              # quad to end
    codes = [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3, MPath.LINETO, MPath.CURVE3, MPath.CURVE3,
             MPath.CURVE3, MPath.CURVE3, MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
    fig.add_artist(PathPatch(MPath(verts, codes), transform=ident, fill=False, lw=0.8, edgecolor="black"))
    fig.savefig(path, dpi=EQ_DPI, facecolor="white", transparent=False)
    plt.close(fig)


def _eq_image(raw: str) -> Path:
    import hashlib
    EQ_DIR.mkdir(parents=True, exist_ok=True)
    path = EQ_DIR / f"eq_{hashlib.sha1(raw.encode()).hexdigest()[:10]}.png"
    if path.exists():
        return path
    s = raw
    if "\\begin{cases}" in s:
        m = re.match(r"(.*?)\\begin\{cases\}(.*)\\end\{cases\}(.*)", s, flags=re.S)
        lhs = m.group(1).strip()
        body = re.sub(r"\\\\\[[^\]]*\]", r"\\\\", m.group(2))
        rows = [[x.strip() for x in r.split("&")] for r in body.split("\\\\") if r.strip()]
        _render_eq_cases(lhs, rows, path)
    else:
        _render_eq_simple(s, path)
    return path


_EQ_COUNTER = {"ch": 0, "n": 0}


def _strip_borders(table) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>' + "".join(
            f'<w:{e} w:val="nil"/>' for e in ("top", "left", "bottom", "right", "insideH", "insideV")
        ) + "</w:tblBorders>")
    tblPr.append(borders)


def render_display_math(doc: docx.Document, raw: str) -> None:
    s = raw.strip()
    s = re.sub(r"^\$\$|\$\$$", "", s).strip()
    s = re.sub(r"\s+", " ", s)
    path = _eq_image(s)
    with Image.open(path) as im:
        wpx, hpx = im.size
    w_in = wpx / EQ_DPI
    num_w, text_w = 0.6, 5.77
    max_w = text_w - 2 * num_w
    if w_in > max_w:
        w_in = max_w
    _EQ_COUNTER["n"] += 1
    label = f"({_EQ_COUNTER['ch']}.{_EQ_COUNTER['n']})"
    t = doc.add_table(rows=1, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _strip_borders(t)
    widths = (num_w, text_w - 2 * num_w, num_w)
    for cell, w in zip(t.rows[0].cells, widths):
        cell.width = Inches(w)
        set_cell_margins(cell, top=60, bottom=60, left=0, right=0)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    for k, w in enumerate(widths):
        t.columns[k].width = Inches(w)
    pm = t.rows[0].cells[1].paragraphs[0]
    pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pm.paragraph_format.line_spacing = 1.0
    pm.paragraph_format.space_after = Pt(0)
    pm.add_run().add_picture(str(path), width=Inches(w_in))
    pn = t.rows[0].cells[2].paragraphs[0]
    pn.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pn.paragraph_format.line_spacing = 1.0
    pn.paragraph_format.space_after = Pt(0)
    r = pn.add_run(label)
    r.font.name = BODY_FONT
    r.font.size = Pt(12)
    prevent_row_split(t.rows[0])
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = Pt(2)


# --------------------------------------------------------------------------- Inline formatting
_INLINE_TOKEN_RE = re.compile(
    r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\$[^$]+\$)"
)


def add_formatted_runs(p, text: str, base_size: float = 12.0, base_italic: bool = False,
                       base_bold: bool = False, font_name: str = BODY_FONT) -> None:
    pos = 0

    def plain(t: str) -> None:
        r = p.add_run(t)
        r.font.name = font_name
        r.font.size = Pt(base_size)
        r.italic = base_italic
        r.bold = base_bold

    for m in _INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            plain(text[pos:m.start()])
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            add_formatted_runs(p, tok[2:-2], base_size, base_italic, True, font_name)
        elif tok.startswith("*") and tok.endswith("*"):
            add_formatted_runs(p, tok[1:-1], base_size, True, base_bold, font_name)
        elif tok.startswith("`") and tok.endswith("`"):
            r = p.add_run(tok[1:-1])
            r.font.name = MONO_FONT
            r.font.size = Pt(max(9.0, base_size - 1.5))
            r.bold = base_bold
        elif tok.startswith("$") and tok.endswith("$"):
            add_math_runs(p, tok[1:-1], base_size, base_bold, base_italic, font_name)
        pos = m.end()
    if pos < len(text):
        plain(text[pos:])



# --------------------------------------------------------------------------- Styles setup
def configure_document(doc: docx.Document) -> None:
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.5)
    sec.right_margin = Inches(1.0)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12)
    normal.font.color.rgb = INK
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(3)

    for lvl, sz, before in ((1, 16, 0), (2, 14, 12), (3, 12, 12), (4, 12, 12)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = BODY_FONT
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = INK
        st.paragraph_format.space_before = Pt(before)
        st.font.italic = False
        st.paragraph_format.space_after = Pt(3)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.keep_with_next = True


def add_body_paragraph(doc: docx.Document, text: str, italic: bool = False,
                       align=WD_ALIGN_PARAGRAPH.JUSTIFY) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(3)
    add_formatted_runs(p, text, base_size=12.0, base_italic=italic)


def add_caption(doc: docx.Document, text: str, space_before: float = 4, space_after: float = 8) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    clean = text.replace("`", "")
    r = p.add_run(clean)
    r.font.name = CAPTION_FONT
    r.font.size = Pt(10)
    r.bold = True
    r.font.color.rgb = INK


def add_figure_or_placeholder(doc: docx.Document, alt: str, rel_path: str) -> None:
    # Resolve relative to docs/report/content/ or docs/report/
    clean_rel = rel_path.lstrip("./")
    if clean_rel.startswith("../"):
        clean_rel = clean_rel[3:]
    cand = ROOT / clean_rel
    if cand.exists():
        with Image.open(cand) as im:
            w_px, h_px = im.size
        aspect = h_px / w_px
        w_in = min(MAX_FIG_W_IN, FIG_W_OVERRIDE_IN.get(cand.name, MAX_FIG_W_IN))
        h_in = w_in * aspect
        if h_in > MAX_FIG_H_IN:
            h_in = MAX_FIG_H_IN
            w_in = h_in / aspect
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run()
        run.add_picture(str(cand), width=Inches(w_in))
    else:
        # Styled placeholder box for screenshots
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Inches(5.2)
        set_cell_shading(cell, "F4F5F7")
        set_cell_margins(cell, top=220, bottom=220, left=160, right=160)
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:top w:val="dashed" w:sz="6" w:space="0" w:color="888888"/>'
            '<w:bottom w:val="dashed" w:sz="6" w:space="0" w:color="888888"/>'
            '<w:left w:val="dashed" w:sz="6" w:space="0" w:color="888888"/>'
            '<w:right w:val="dashed" w:sz="6" w:space="0" w:color="888888"/>'
            "</w:tcBorders>"
        ))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(f"[Screenshot Placeholder]\n{clean_rel}")
        r.font.name = BODY_FONT
        r.font.size = Pt(10.5)
        r.italic = True
        r.font.color.rgb = MUTED
    add_caption(doc, alt, space_before=4, space_after=10)


def add_screenshot_grid(doc: docx.Document, imgs: list[tuple[str, str]], tight: bool = False) -> None:
    """Render a 2-column grid of screenshots or placeholders."""
    rows_cnt = (len(imgs) + 1) // 2
    tbl = doc.add_table(rows=rows_cnt, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in tbl.rows:
        prevent_row_split(row)  # keep each screenshot with its caption on one page
    for idx, (alt, rel_path) in enumerate(imgs):
        r_i, c_i = divmod(idx, 2)
        cell = tbl.cell(r_i, c_i)
        cell.width = Inches(2.75)
        set_cell_margins(cell, top=60, bottom=60, left=60, right=60)
        clean_rel = rel_path.lstrip("./")
        if clean_rel.startswith("../"):
            clean_rel = clean_rel[3:]
        cand = ROOT / clean_rel
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        if cand.exists():
            p.add_run().add_picture(str(cand), width=Inches(2.3))
        else:
            set_cell_shading(cell, "F4F5F7")
            r = p.add_run(f"[Screenshot Placeholder]\n{clean_rel}")
            r.font.name = BODY_FONT
            r.font.size = Pt(9.0)
            r.italic = True
            r.font.color.rgb = MUTED
        p_cap = cell.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.line_spacing = 1.05
        rc = p_cap.add_run(alt.replace("`", ""))
        rc.font.name = CAPTION_FONT
        rc.font.size = Pt(9.0)
        rc.bold = True
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0 if tight else 4)
    if tight:
        sp.paragraph_format.line_spacing = Pt(2)
        sp.add_run().font.size = Pt(2)


def add_table(doc: docx.Document, rows: list[list[str]], caption: str | None = None) -> None:
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption.replace("`", ""))
        r.font.name = CAPTION_FONT
        r.font.size = Pt(10)
        r.bold = True
    ncols = len(rows[0])
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    font_sz = 9.0 if ncols >= 4 else 9.5
    # Size columns by content (short columns stay narrow, long text gets room) so tables stay compact
    def _len(s: str) -> int:
        return len(re.sub(r"[`*$\\]", "", s.strip()))
    weights = []
    for c in range(ncols):
        col = [_len(r[c]) for r in rows if c < len(r)]
        body = col[1:] or col
        weights.append(max(col[0] * 0.8, sum(body) / len(body), max(body) * 0.35, 4))
    total_in = 5.9

    # Each column must fit its longest unbreakable word (code tokens are wider monospace)
    def _min_width(c: int) -> float:
        best = 0.0
        for ri, r in enumerate(rows):
            if c >= len(r):
                continue
            for code in re.findall(r"`([^`]+)`", r[c]):
                best = max(best, max(len(t) for t in code.split()) * 0.078)
            plain = re.sub(r"`[^`]+`", " ", r[c])
            for t in re.sub(r"[*$\\]", "", plain).split():
                best = max(best, len(t) * (0.08 if ri == 0 else 0.068))  # header is bold
        return max(0.5, best + 0.16)

    mins = [_min_width(c) for c in range(ncols)]
    widths = [max(m, total_in * w / sum(weights)) for m, w in zip(mins, weights)]
    for _ in range(5):  # shrink only the columns that have slack above their minimum
        excess = sum(widths) - total_in
        slack = [w - m for w, m in zip(widths, mins)]
        if excess <= 0.01 or sum(slack) <= 0:
            break
        widths = [w - excess * s / sum(slack) for w, s in zip(widths, slack)]
    tbl.autofit = False
    for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 1440)))
    for row in tbl.rows:
        for c, w in enumerate(widths):
            row.cells[c].width = Inches(w)
    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        prevent_row_split(row)
        if r_idx == 0:
            repeat_header_row(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            if r_idx == 0:
                set_cell_shading(cell, "EAECEF")
            set_cell_margins(cell, top=35, bottom=35, left=60, right=60)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_after = Pt(0)
            # Chain every row to the next so the whole table (with its caption) stays on one page
            p.paragraph_format.keep_with_next = r_idx < len(rows) - 1
            add_formatted_runs(p, val.strip(), base_size=font_sz, base_bold=(r_idx == 0))
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def add_code_block(doc: docx.Document, lines: list[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(5.4)
    set_cell_shading(cell, "F5F5F5")
    set_cell_margins(cell, top=55, bottom=55, left=110, right=100)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("\n".join(lines))
    r.font.name = MONO_FONT
    r.font.size = Pt(8.5)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


# --------------------------------------------------------------------------- Front matter builder
def build_front_matter(doc: docx.Document, toc_entries: list[tuple[str, int, str]] | None = None) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Build title page, declaration, certificate, acknowledgement, abstract, TOC, lists."""
    sec0 = doc.sections[0]
    set_section_page_numbering(sec0, fmt="lowerRoman", start=1)
    add_page_number_field(sec0.footer.paragraphs[0], fmt="lowerRoman")
    sec0.footer.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # --- 1. Title Page ---
    def tp_line(text: str, size: float, bold: bool = False, italic: bool = False,
                before: float = 0, after: float = 6) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.35
        r = p.add_run(text)
        r.font.name = BODY_FONT
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic

    tp_line("OpenKYC", 26, bold=True, before=40, after=6)
    tp_line(
        "A Multi-Modal Biometric Identity Verification Platform\nwith an AI-Driven Verification Call",
        17, bold=True, after=24,
    )
    tp_line("Submitted in partial fulfilment of the requirements for the award of the degree of", 12, italic=True, after=8)
    tp_line("BACHELOR OF TECHNOLOGY", 14, bold=True, after=2)
    tp_line("in", 12, after=2)
    tp_line("COMPUTER SCIENCE AND ENGINEERING", 14, bold=True, after=0)

    # JECRC logo between the degree block and the student names (JU sample layout)
    logo = Path(__file__).resolve().parent / "assets" / "jecrc_logo.jpeg"
    lp = doc.add_paragraph()
    lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lp.paragraph_format.space_before = Pt(40)
    lp.paragraph_format.space_after = Pt(40)
    lp.add_run().add_picture(str(logo), width=Inches(2.6))

    tp_line("Submitted By:", 12, bold=True, after=4)
    tp_line("Ayush Sharma (23BCON1435)", 12, after=2)
    tp_line("Yash Sharma (23BCON1434)", 12, after=22)

    tp_line("Under the Supervision of", 12, bold=True, after=4)
    tp_line("Mr. Abhinav Kumar", 12, bold=True, after=2)
    tp_line("(Assistant Professor)", 12, after=30)

    tp_line("Department of Computer Science and Engineering", 13, bold=True, after=4)
    tp_line("JECRC University, Jaipur", 13, bold=True, after=4)
    tp_line("Session: 2026–27", 12, bold=True, after=0)

    # Parse front_matter.md sections
    fm_text = (CONTENT_DIR / "00_front_matter.md").read_text(encoding="utf-8")
    sections = [s.strip() for s in fm_text.split("\n---\n")]

    def sec_heading(title: str) -> None:
        doc.add_page_break()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(14)
        r = p.add_run(title)
        r.font.name = BODY_FONT
        r.font.size = Pt(16)
        r.bold = True

    # --- 2. Declaration ---
    sec_heading("DECLARATION")
    decl_lines = [l for l in sections[1].splitlines() if not l.startswith("#") and not l.startswith("<!--")]
    for block in "\n".join(decl_lines).strip().split("\n\n"):
        if "Signature of Student" in block or "Counter Signature" in block or block.startswith("Date:"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.line_spacing = 1.35
            add_formatted_runs(p, block.strip(), base_size=12)
        else:
            add_body_paragraph(doc, block.strip())

    # --- 3. Certificate ---
    sec_heading("CERTIFICATE")
    cert_lines = [l for l in sections[2].splitlines() if not l.startswith("#")]
    for block in "\n".join(cert_lines).strip().split("\n\n"):
        if "Signature)" in block or block.startswith("Date:"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.line_spacing = 1.35
            add_formatted_runs(p, block.strip(), base_size=12)
        else:
            add_body_paragraph(doc, block.strip())

    # --- 4. Acknowledgement ---
    sec_heading("ACKNOWLEDGEMENT")
    ack_lines = [l for l in sections[3].splitlines() if not l.startswith("#")]
    for block in "\n".join(ack_lines).strip().split("\n\n"):
        if re.search(r"\(\d{2}[A-Z]{4}\d{4}\)", block):  # signature names: right-aligned, never justified
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.line_spacing = 1.35
            add_formatted_runs(p, block.strip(), base_size=12)
        else:
            add_body_paragraph(doc, block.strip())

    # --- 5. Abstract (16pt bold-italic heading, two 12pt blank lines after, 12pt italic justified) ---
    doc.add_page_break()
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs.paragraph_format.space_before = Pt(0)
    p_abs.paragraph_format.space_after = Pt(24)
    r_abs = p_abs.add_run("ABSTRACT")
    r_abs.font.name = BODY_FONT
    r_abs.font.size = Pt(16)
    r_abs.bold = True
    r_abs.italic = True

    abs_lines = [l for l in sections[4].splitlines() if not l.startswith("#")]
    for block in "\n".join(abs_lines).strip().split("\n\n"):
        txt = block.strip()
        if txt.startswith("**Keywords:**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(10)
            add_formatted_runs(p, txt, base_size=12)
        else:
            if txt.startswith("*") and txt.endswith("*"):
                txt = txt[1:-1].strip()
            add_body_paragraph(doc, txt, italic=True)

    # --- 6. Table of Contents ---
    sec_heading("TABLE OF CONTENTS")
    add_toc_entries(doc, toc_entries or [])

    return [], []


# --------------------------------------------------------------------------- Markdown chapter renderer
def parse_md_table(lines: list[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for idx, line in enumerate(lines):
        if idx == 1 and set(line.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


def render_markdown_file(doc: docx.Document, path: Path, page_break_before: bool = True) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    n = len(lines)
    pending_table_caption: str | None = None
    first_h1 = True
    _EQ_COUNTER["ch"] = int(path.name[:2])
    _EQ_COUNTER["n"] = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Code block
        if stripped.startswith("```"):
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            add_code_block(doc, code_lines)
            continue

        # Display math $$ ... $$
        if stripped.startswith("$$"):
            math_lines = [stripped]
            if not (stripped.endswith("$$") and len(stripped) > 4):
                i += 1
                while i < n and not lines[i].strip().endswith("$$"):
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    math_lines.append(lines[i])
            render_display_math(doc, " ".join(math_lines))
            i += 1
            continue

        # Headings
        if stripped.startswith("# "):
            title = stripped[2:].strip().upper()
            p = doc.add_heading(title, level=1)
            if page_break_before and first_h1:
                p.paragraph_format.page_break_before = True
            first_h1 = False
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue
        if stripped.startswith("## "):
            doc.add_heading(stripped[3:].strip(), level=2)
            i += 1
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:].strip(), level=3)
            i += 1
            continue
        if stripped.startswith("#### "):
            doc.add_heading(stripped[5:].strip(), level=4)
            i += 1
            continue

        # Image(s) ![alt](path) — render consecutive screenshot placeholders in a 2-column grid
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            imgs = [(m_img.group(1), m_img.group(2))]
            while i + 1 < n:
                m_nxt = re.match(r"^!\[(.*?)\]\((.*?)\)$", lines[i + 1].strip())
                if m_nxt and "screenshots/" in m_nxt.group(2) and "screenshots/" in imgs[0][1]:
                    imgs.append((m_nxt.group(1), m_nxt.group(2)))
                    i += 1
                else:
                    break
            if len(imgs) > 1:
                # one table per row so the grid can flow across pages instead of jumping whole
                for k in range(0, len(imgs), 2):
                    add_screenshot_grid(doc, imgs[k:k + 2], tight=k + 2 < len(imgs))
            else:
                add_figure_or_placeholder(doc, imgs[0][0], imgs[0][1])
            i += 1
            continue

        # Table caption line: **Table X.Y: ...**
        if stripped.startswith("**Table ") and stripped.endswith("**"):
            pending_table_caption = stripped[2:-2].strip()
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|"):
            tbl_lines: list[str] = []
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            rows = parse_md_table(tbl_lines)
            add_table(doc, rows, caption=pending_table_caption)
            pending_table_caption = None
            continue

        # Bullet list
        if stripped.startswith("- "):
            while i < n and lines[i].strip().startswith("- "):
                item = lines[i].strip()[2:].strip()
                p = doc.add_paragraph(style="List Bullet")
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_after = Pt(4)
                add_formatted_runs(p, item, base_size=12.0)
                i += 1
            continue

        # Numbered list
        if re.match(r"^\d+\.\s+", stripped):
            num_id = new_numbering_restart(doc)
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                p = doc.add_paragraph(style="List Number")
                set_num_id(p, num_id)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_after = Pt(4)
                add_formatted_runs(p, item, base_size=12.0)
                i += 1
            continue

        # IEEE References [1] ...
        if re.match(r"^\[\d+\]\s+", stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Inches(0.35)
            p.paragraph_format.first_line_indent = Inches(-0.35)
            p.paragraph_format.line_spacing = 1.35
            p.paragraph_format.space_after = Pt(5)
            add_formatted_runs(p, stripped, base_size=12.0)
            i += 1
            continue

        # Normal paragraph (consume consecutive non-special lines)
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("$$")
                or nxt.startswith("|")
                or nxt.startswith("- ")
                or nxt.startswith("![")
                or nxt.startswith("**Table ")
                or re.match(r"^\d+\.\s+", nxt)
                or re.match(r"^\[\d+\]\s+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        add_body_paragraph(doc, " ".join(para_lines))


def add_front_lists(doc: docx.Document) -> None:
    """Add List of Figures, List of Tables, and List of Abbreviations before Chapter 1."""
    def heading(title: str) -> None:
        doc.add_page_break()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(12)
        r = p.add_run(title)
        r.font.name = BODY_FONT
        r.font.size = Pt(16)
        r.bold = True

    # Parse FIGURE_PLAN.md for figures and tables
    plan_lines = (ROOT / "FIGURE_PLAN.md").read_text(encoding="utf-8").splitlines()
    fig_rows: list[list[str]] = []
    tbl_rows: list[list[str]] = []
    mode = None
    for ln in plan_lines:
        if ln.startswith("## List of Figures"):
            mode = "fig"; continue
        if ln.startswith("## List of Tables"):
            mode = "tbl"; continue
        if ln.strip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if cells[0].startswith("---"):
                continue
            if mode == "fig":
                fig_rows.append(cells[:2])
            elif mode == "tbl":
                tbl_rows.append(cells)

    heading("LIST OF FIGURES")
    add_table(doc, fig_rows)

    heading("LIST OF TABLES")
    add_table(doc, tbl_rows)

    # List of Abbreviations from 00_front_matter.md
    fm_text = (CONTENT_DIR / "00_front_matter.md").read_text(encoding="utf-8")
    abbr_sec = fm_text.split("# LIST OF ABBREVIATIONS")[-1].strip().splitlines()
    abbr_lines = [l for l in abbr_sec if l.strip().startswith("|")]
    heading("LIST OF ABBREVIATIONS")
    add_table(doc, parse_md_table(abbr_lines))


def collect_headings() -> list[tuple[str, int]]:
    """Collect (title, level) from front matter and chapters 1..8."""
    headings: list[tuple[str, int]] = [
        ("DECLARATION", 1),
        ("CERTIFICATE", 1),
        ("ACKNOWLEDGEMENT", 1),
        ("ABSTRACT", 1),
        ("LIST OF FIGURES", 1),
        ("LIST OF TABLES", 1),
        ("LIST OF ABBREVIATIONS", 1),
    ]
    for fname in ("01_introduction.md", "02_literature_review.md", "03_system_design.md",
                  "04_implementation.md", "05_testing_results.md", "06_conclusion.md",
                  "07_references.md", "08_appendices.md"):
        in_code = False
        for ln in (CONTENT_DIR / fname).read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if s.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            if s.startswith("# "):
                headings.append((s[2:].strip().upper(), 1))
            elif s.startswith("## "):
                headings.append((s[3:].strip(), 2))
    return headings


def extract_toc_entries(pdf_path: Path) -> list[tuple[str, int, str]]:
    import subprocess
    txt = subprocess.check_output(["pdftotext", str(pdf_path), "-"]).decode("utf-8", errors="ignore")
    pages = txt.split("\x0c")
    headings = collect_headings()
    entries: list[tuple[str, int, str]] = []
    # Skip title page (0) and any TABLE OF CONTENTS pages so TOC entries don't self-match
    search_start = 1
    for p_idx in range(1, len(pages)):
        first_line = next((l.strip() for l in pages[p_idx].splitlines() if l.strip()), "")
        if first_line == "TABLE OF CONTENTS":
            # Advance past TOC pages to the page that starts with LIST OF FIGURES
            for q_idx in range(p_idx + 1, len(pages)):
                q_first = next((l.strip() for l in pages[q_idx].splitlines() if l.strip()), "")
                if q_first == "LIST OF FIGURES":
                    search_start = q_idx
                    break
            break
    # Front-matter items before TOC (DECLARATION..ABSTRACT) are between page 1 and TOC
    fm_titles = {"DECLARATION", "CERTIFICATE", "ACKNOWLEDGEMENT", "ABSTRACT"}
    for title, lvl in headings:
        found_label = ""
        start_at = 1 if title in fm_titles else search_start
        for p_idx in range(start_at, len(pages)):
            lines = [l.strip() for l in pages[p_idx].splitlines() if l.strip()]
            if any(title in l for l in lines):
                pg_nums = [l for l in lines if re.fullmatch(r"[ivxlcdm]+|\d+", l)]
                found_label = pg_nums[-1] if pg_nums else str(p_idx + 1)
                if title not in fm_titles:
                    search_start = p_idx
                break
        entries.append((title, lvl, found_label))
    return entries


def force_fonts(doc: docx.Document) -> None:
    """Strip theme-font references (they override named fonts, giving Noto Sans headings) and
    set ascii/hAnsi/cs/eastAsia explicitly on every rFonts element."""
    roots = [doc.element, doc.styles.element]
    for sec in doc.sections:
        roots += [sec.footer._element, sec.first_page_footer._element]
    for root in roots:
        for rf in root.iter(qn("w:rFonts")):
            name = rf.get(qn("w:ascii")) or rf.get(qn("w:hAnsi")) or BODY_FONT
            for a in list(rf.attrib):
                del rf.attrib[a]
            for a in ("ascii", "hAnsi", "cs", "eastAsia"):
                rf.set(qn("w:" + a), name)


def build_docx(toc_entries: list[tuple[str, int, str]] | None = None) -> None:
    doc = docx.Document()
    configure_document(doc)
    build_front_matter(doc, toc_entries)
    add_front_lists(doc)

    # New section for Chapter 1 onwards: Arabic page numbering starting at 1
    sec1 = doc.add_section()
    sec1.page_width = Mm(210)
    sec1.page_height = Mm(297)
    sec1.top_margin = Inches(1.0)
    sec1.bottom_margin = Inches(1.0)
    sec1.left_margin = Inches(1.5)
    sec1.right_margin = Inches(1.0)
    sec1.different_first_page_header_footer = False
    sec1.footer.is_linked_to_previous = False
    set_section_page_numbering(sec1, fmt="decimal", start=1)
    fp = sec1.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(fp, fmt="decimal")

    chapters = [
        ("01_introduction.md", False),  # already on new section page
        ("02_literature_review.md", True),
        ("03_system_design.md", True),
        ("04_implementation.md", True),
        ("05_testing_results.md", True),
        ("06_conclusion.md", True),
        ("07_references.md", True),
        ("08_appendices.md", True),
    ]
    for fname, pb in chapters:
        render_markdown_file(doc, CONTENT_DIR / fname, page_break_before=pb)

    force_fonts(doc)
    doc.save(OUT_DOCX)
    print(f"Saved {OUT_DOCX}")


def main() -> None:
    import subprocess
    # Pass 1: build with placeholder TOC, convert to PDF, extract page numbers
    build_docx([])
    subprocess.run([
        "soffice", "-env:UserInstallation=file:///tmp/lo_profile", "--headless",
        "--convert-to", "pdf", "--outdir", str(ROOT), str(OUT_DOCX),
    ], check=True)
    pdf_path = ROOT / "OpenKYC_Major_Project_Report.pdf"
    entries = extract_toc_entries(pdf_path)
    # Pass 2: rebuild with populated TOC (run twice so TOC pagination shift stabilizes)
    build_docx(entries)
    subprocess.run([
        "soffice", "-env:UserInstallation=file:///tmp/lo_profile", "--headless",
        "--convert-to", "pdf", "--outdir", str(ROOT), str(OUT_DOCX),
    ], check=True)
    entries = extract_toc_entries(pdf_path)
    build_docx(entries)
    subprocess.run([
        "soffice", "-env:UserInstallation=file:///tmp/lo_profile", "--headless",
        "--convert-to", "pdf", "--outdir", str(ROOT), str(OUT_DOCX),
    ], check=True)
    print(f"Final PDF ready: {pdf_path} ({len(entries)} TOC entries)")


if __name__ == "__main__":
    main()
