"""Build OpenKYC_IEEE_Paper.pdf from content.md.

python-docx writes an intermediate .docx into a temporary directory, LibreOffice converts it to PDF,
and the .docx is deleted with the temporary directory. Run:
    uv run -q --no-project --with python-docx --with pillow python build_paper.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content.md"
OUT_PDF = ROOT / "OpenKYC_IEEE_Paper.pdf"

FONT = "Times New Roman"
MONO = "Courier New"
PAGE_W, PAGE_H = 8.27, 11.69          # A4, as in the template
MARGIN_LR = 0.7
MARGIN_TB = 0.75
GAP = 0.25
COL_W = (PAGE_W - 2 * MARGIN_LR - GAP) / 2
ROMAN_TITLE_SMALL = {"and", "of", "with"}


# ------------------------------------------------------------------ run / paragraph helpers
def set_font(run, size=10, bold=False, italic=False, mono=False, small_caps=False):
    name = MONO if mono else FONT
    run.font.name = name
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), name)
    run.font.size = Pt(size - 1.5 if mono else size)
    run.font.bold = bold
    run.font.italic = italic
    if small_caps:
        run.font.small_caps = True


def parse_inline(text: str, base_italic=False, base_bold=False):
    """Yield (text, italic, bold, mono, script) from a light markup: *i*, **b**, `m`, _{sub}, ^{sup}."""
    out = []

    def walk(s, italic, bold, script):
        i, buf = 0, ""

        def flush():
            nonlocal buf
            if buf:
                out.append((buf, italic, bold, False, script))
                buf = ""

        while i < len(s):
            if s.startswith("**", i):
                j = s.find("**", i + 2)
                flush()
                walk(s[i + 2:j], italic, True, script)
                i = j + 2
            elif s[i] == "*":
                j = s.find("*", i + 1)
                flush()
                walk(s[i + 1:j], not italic, bold, script)
                i = j + 1
            elif s[i] == "`":
                j = s.find("`", i + 1)
                flush()
                out.append((s[i + 1:j], False, bold, True, script))
                i = j + 1
            elif s[i] in "_^" and i + 1 < len(s) and s[i + 1] == "{":
                depth, j = 1, i + 2
                while depth:
                    depth += {"{": 1, "}": -1}.get(s[j], 0)
                    j += 1
                flush()
                walk(s[i + 2:j - 1], italic, bold, "sub" if s[i] == "_" else "sup")
                i = j
            else:
                buf += s[i]
                i += 1
        flush()

    walk(text, base_italic, base_bold, None)
    return out


def add_runs(p, text, size=10, italic=False, bold=False):
    for t, it, b, mono, script in parse_inline(text, italic, bold):
        r = p.add_run(t)
        set_font(r, size, bold=b, italic=it, mono=mono)
        if script == "sub":
            r.font.subscript = True
        elif script == "sup":
            r.font.superscript = True


def fmt(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=0, first=None, left=None, keep_next=False, line=None):
    pf = p.paragraph_format
    p.alignment = align
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if first is not None:
        pf.first_line_indent = Inches(first)
    if left is not None:
        pf.left_indent = Inches(left)
    pf.keep_with_next = keep_next
    pf.widow_control = True
    pf.line_spacing = line if line else 1.0


def tab(p, pos, kind=WD_TAB_ALIGNMENT.LEFT):
    p.paragraph_format.tab_stops.add_tab_stop(Inches(pos), kind)


def caps_runs(p, text, big=10, small=8):
    """IEEE-style small caps drawn explicitly: each word's first letter at full size, the rest as smaller capitals."""
    words = text.split()
    for i, w in enumerate(words):
        lead, rest = w[0], w[1:]
        if w.lower() in ROMAN_TITLE_SMALL and i > 0:
            lead, rest = "", w
        if lead:
            set_font(p.add_run(lead.upper()), big)
        if rest:
            set_font(p.add_run(rest.upper()), small)
        if i < len(words) - 1:
            set_font(p.add_run(" "), small)


# ------------------------------------------------------------------ blocks
def heading(doc, text):
    m = re.match(r"([IVX]+)\. (.+)", text)
    num, title = m.group(1), m.group(2)
    words = [w.capitalize() if w.lower() not in ROMAN_TITLE_SMALL else w.lower() for w in title.split()]
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before=9, after=4, keep_next=True)
    set_font(p.add_run(num + ". "), 10)
    caps_runs(p, " ".join(words), 10, 8)
    return p


def subheading(doc, text):
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.LEFT, before=5, after=2, keep_next=True)
    add_runs(p, text, 10, italic=True)


def body(doc, text, first=0.17):
    p = doc.add_paragraph()
    fmt(p, first=first)
    m = re.match(r"(\d+\))\s+(.*)", text)
    if m:
        fmt(p, first=-0.25, left=0.25, after=2)
        tab(p, 0.25)
        text = m.group(1) + "\t" + m.group(2)
    add_runs(p, text, 10)
    return p


def equation(doc, text, number, cases=False):
    lines = [s.strip() for s in text.split("##")]
    for idx, ln in enumerate(lines):
        p = doc.add_paragraph()
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, before=3 if idx == 0 else 0, after=3 if idx == len(lines) - 1 else 0,
            keep_next=idx < len(lines) - 1)
        if cases:
            p.paragraph_format.left_indent = Inches(0.62)
            p.paragraph_format.first_line_indent = Inches(-0.62)
            tab(p, 0.62)
            tab(p, COL_W, WD_TAB_ALIGNMENT.RIGHT)
            if idx == 0:
                lhs, rest = ln.split(" = ", 1)
                add_runs(p, lhs + " =\t" + rest, 10)
                add_runs(p, f"\t({number})", 10)
            else:
                add_runs(p, "\t" + ln, 10)
        else:
            tab(p, COL_W / 2, WD_TAB_ALIGNMENT.CENTER)
            tab(p, COL_W, WD_TAB_ALIGNMENT.RIGHT)
            add_runs(p, "\t" + ln, 10)
            if idx == 0:
                add_runs(p, f"\t({number})", 10)
    return p


def set_cell(cell, text, size=8, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    fmt(p, align)
    add_runs(p, text, size, bold=bold)


def cell_borders(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge, sz in edges.items():
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:color"), "000000")
        b.append(e)
    tcPr.append(b)


def cell_margins(table, top=25, bottom=25, left=60, right=60):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for side, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def fix_table_grid(t, widths):
    tblPr = t._tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")) + tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(int(sum(widths) * 1440)))
    w.set(qn("w:type"), "dxa")
    tblPr.append(w)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    for gc, wd in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(wd * 1440)))


def table(doc, caption, rows, number, widths):
    roman = ["I", "II", "III", "IV", "V"][number - 1]
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before=6, keep_next=True)
    set_font(p.add_run(f"TABLE {roman}"), 8)
    p = doc.add_paragraph()
    words = [w.capitalize() if w.lower() not in ROMAN_TITLE_SMALL else w.lower() for w in caption.rstrip(".").split()]
    # keep numerals and parenthesised counts readable in small caps
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, after=3, keep_next=True)
    caps_runs(p, " ".join(words), 8, 6.5)
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell_margins(t)
    fix_table_grid(t, widths)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            c = t.cell(ri, ci)
            c.width = Inches(widths[ci])
            set_cell(c, val, 8, bold=(ri == 0), align=WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER)
            edges = {}
            if ri == 0:
                edges = {"top": 8, "bottom": 4}
            if ri == len(rows) - 1:
                edges["bottom"] = 8
            if edges:
                cell_borders(c, **edges)
            if ri < len(rows) - 1:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    sp = doc.add_paragraph()
    fmt(sp, after=2)
    sp.paragraph_format.line_spacing = Pt(4)


def figure(doc, path, caption, number, span, base):
    img = base / path
    width = COL_W if span == "col" else 4.8
    if span != "col":
        sec = doc.add_section(WD_SECTION.NEW_PAGE)  # wide figure starts at the top of a page
        page_setup(sec)
        set_cols(sec, 1)
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before=4, keep_next=(span == "col"))
    p.add_run().add_picture(str(img), width=Inches(width))
    c = doc.add_paragraph()
    fmt(c, WD_ALIGN_PARAGRAPH.JUSTIFY, before=2, after=6)
    set_font(c.add_run(f"Fig. {number}.  "), 8)
    add_runs(c, caption, 8)
    if span != "col":
        sec = doc.add_section(WD_SECTION.CONTINUOUS)
        page_setup(sec)
        set_cols(sec, 2)


def reference(doc, text):
    m = re.match(r"\[(\d+)\]\s+(.*)", text)
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.LEFT, after=1, first=-0.3, left=0.3)
    tab(p, 0.3)
    add_runs(p, f"[{m.group(1)}]\t{m.group(2)}", 8)


# ------------------------------------------------------------------ layout
def set_cols(section, num, gap_in=GAP, sep=False):
    sectPr = section._sectPr
    for c in sectPr.findall(qn("w:cols")):
        sectPr.remove(c)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(num))
    cols.set(qn("w:space"), str(int(gap_in * 1440)))
    if sep:
        cols.set(qn("w:sep"), "1")
    grid = sectPr.find(qn("w:docGrid"))
    if grid is not None:
        grid.addprevious(cols)
    else:
        sectPr.append(cols)


def page_setup(section):
    section.page_width, section.page_height = Inches(PAGE_W), Inches(PAGE_H)
    section.left_margin = section.right_margin = Inches(MARGIN_LR)
    section.top_margin = section.bottom_margin = Inches(MARGIN_TB)
    section.footer_distance = Inches(0.4)


def footer_page_number(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    set_font(r, 9)
    for kind, txt in (("begin", None), (None, " PAGE "), ("end", None)):
        if kind:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)


def force_fonts(doc):
    """Strip theme-font references (they override named fonts) and set every rFonts explicitly."""
    roots = [doc.element, doc.styles.element]
    for sec in doc.sections:
        roots.append(sec.footer._element)
    for root in roots:
        for rf in root.iter(qn("w:rFonts")):
            name = rf.get(qn("w:ascii")) or rf.get(qn("w:hAnsi")) or FONT
            for a in list(rf.attrib):
                del rf.attrib[a]
            for a in ("ascii", "hAnsi", "cs", "eastAsia"):
                rf.set(qn("w:" + a), name)


def title_block(doc, title):
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before=0, after=8, line=1.0)
    set_font(p.add_run(title), 24)
    authors = [("Ayush Sharma", None), ("Yash Sharma", None), ("Abhinav Kumar", "Assistant Professor")]
    t = doc.add_table(rows=1, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    w = (PAGE_W - 2 * MARGIN_LR) / 3
    fix_table_grid(t, [w] * 3)
    for i, (name, role) in enumerate(authors):
        c = t.cell(0, i)
        c.width = Inches(w)
        c.text = ""
        p = c.paragraphs[0]
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, after=1)
        set_font(p.add_run(name), 11)
        lines = ([role] if role else []) + ["Department of Computer Science and Engineering", "JECRC University", "Jaipur, India"]
        for ln in lines:
            q = c.add_paragraph()
            fmt(q, WD_ALIGN_PARAGRAPH.CENTER)
            set_font(q.add_run(ln), 9, italic=True)
    sp = doc.add_paragraph()
    fmt(sp, after=4)


def abstract_para(doc, label, text):
    p = doc.add_paragraph()
    fmt(p, first=0.17, after=4 if label == "Abstract" else 8)
    r = p.add_run(label + "—")  # IEEE label separator, the only dash in the paper
    set_font(r, 9, bold=True, italic=True)
    for t, it, b, mono, script in parse_inline(text):
        r = p.add_run(t)
        set_font(r, 9, bold=True, italic=(label != "Abstract"), mono=mono)


# ------------------------------------------------------------------ main
def build(docx_path: Path):
    lines = CONTENT.read_text(encoding="utf-8").splitlines()
    doc = docx.Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10)
    page_setup(doc.sections[0])
    set_cols(doc.sections[0], 1)

    i, n_fig, n_tab, n_eq = 0, 0, 0, 0
    started_cols = False
    base = ROOT

    def start_columns():
        nonlocal started_cols
        if started_cols:
            return
        sec = doc.add_section(WD_SECTION.CONTINUOUS)
        page_setup(sec)
        set_cols(sec, 2)
        started_cols = True

    while i < len(lines):
        ln = lines[i].rstrip()
        i += 1
        if not ln:
            continue
        if ln.startswith("# "):
            title_block(doc, ln[2:])
        elif ln.startswith("ABSTRACT:"):
            start_columns()
            abstract_para(doc, "Abstract", ln[9:].strip())
        elif ln.startswith("KEYWORDS:"):
            abstract_para(doc, "Index Terms", ln[9:].strip())
        elif ln.startswith("## REFERENCES"):
            p = heading_plain(doc, "References")
        elif ln.startswith("## "):
            heading(doc, ln[3:])
        elif ln.startswith("### "):
            subheading(doc, ln[4:])
        elif ln.startswith("FIG:"):
            path, cap, span = [s.strip() for s in ln[4:].split("|")]
            n_fig += 1
            figure(doc, path, cap, n_fig, span, base)
        elif ln.startswith("TABLE:"):
            n_tab += 1
            cap = ln[6:].strip()
            rows = []
            while i < len(lines) and lines[i].strip():
                rows.append([c.strip() for c in lines[i].split("|")])
                i += 1
            widths = {1: [1.9, COL_W - 1.9 - 0.12], 2: [COL_W - 0.7 - 0.12, 0.7]}[n_tab]
            table(doc, cap, rows, n_tab, widths)
        elif ln.startswith("EQ"):
            cases = ln.startswith("EQ-CASES:")
            n_eq += 1
            equation(doc, ln.split(":", 1)[1].strip(), n_eq, cases)
        elif re.match(r"\[\d+\] ", ln):
            reference(doc, ln)
        else:
            body(doc, ln)

    footer_page_number(doc.sections[0])
    force_fonts(doc)
    doc.save(str(docx_path))


def heading_plain(doc, text):
    p = doc.add_paragraph()
    fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before=9, after=4, keep_next=True)
    caps_runs(p, text, 10, 8)
    return p


def main():
    with tempfile.TemporaryDirectory(prefix="openkyc_paper_") as tmp:
        tmpdir = Path(tmp)
        docx_path = tmpdir / "OpenKYC_IEEE_Paper.docx"
        build(docx_path)
        subprocess.run(
            ["soffice", f"-env:UserInstallation=file://{tmpdir}/lo_profile", "--headless",
             "--convert-to", "pdf", "--outdir", str(tmpdir), str(docx_path)],
            check=True, capture_output=True,
        )
        shutil.copyfile(tmpdir / "OpenKYC_IEEE_Paper.pdf", OUT_PDF)
    print("wrote", OUT_PDF)


if __name__ == "__main__":
    main()
