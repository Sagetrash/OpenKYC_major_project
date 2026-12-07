"""Tiny SVG helper used by gen_figures.py (stdlib only)."""
from xml.sax.saxutils import escape

FONT = "Times New Roman, Liberation Serif, serif"
INK = "#222222"
ACC = "#3F51B5"
GREY = "#F2F2F2"
R = 6  # box radius


def tw(s, size, bold=False):
    return len(s) * size * (0.50 if bold else 0.46)


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.o = []
        self.warn = []

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=15, anchor="middle", bold=False, italic=False, fill=INK, check=None):
        if check and tw(s, size, bold) > check:
            self.warn.append(f"overflow '{s}' {tw(s,size,bold):.0f}>{check}")
        st = f' font-weight="bold"' if bold else ""
        st += ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{st}>{escape(s)}</text>')

    def lines(self, cx, cy, ls, size=15, anchor="middle", bold_first=False, fill=INK, check=None, lh=1.28):
        """Vertically centred block of lines around cy."""
        n = len(ls)
        y0 = cy - (n - 1) * size * lh / 2 + size * 0.34
        for i, l in enumerate(ls):
            self.text(cx, y0 + i * size * lh, l, size, anchor, bold=(bold_first and i == 0), fill=fill, check=check)

    def rect(self, x, y, w, h, fill="white", stroke=INK, sw=1.5, dash=None, r=R):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def box(self, x, y, w, h, ls, size=15, fill="white", stroke=INK, bold_first=False, dash=None, tcolor=INK, r=R, sw=1.5):
        self.rect(x, y, w, h, fill, stroke, sw, dash, r)
        if isinstance(ls, str):
            ls = [ls]
        self.lines(x + w / 2, y + h / 2, ls, size, bold_first=bold_first, fill=tcolor, check=w - 10)
        if (len(ls)) * size * 1.28 > h:
            self.warn.append(f"vertical overflow {ls[0]}")

    def line(self, pts, arrow=True, dash=None, stroke=INK, sw=1.5, start=False, marker="arr"):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        a = f' marker-end="url(#{marker})"' if arrow else ""
        s = f' marker-start="url(#{marker}s)"' if start else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{da}{a}{s}/>')

    def label(self, x, y, s, size=13, anchor="middle", italic=False, fill=INK, bg=True):
        w = tw(s, size) + 8
        if bg:
            bx = x - w / 2 if anchor == "middle" else (x - 4 if anchor == "start" else x - w + 4)
            self.add(f'<rect x="{bx:.1f}" y="{y - size * 0.85:.1f}" width="{w:.1f}" height="{size * 1.25:.1f}" fill="white"/>')
        self.text(x, y, s, size, anchor, italic=italic, fill=fill)

    def ellipse(self, cx, cy, rx, ry, ls, size=14, fill="white", stroke=INK, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>')
        if isinstance(ls, str):
            ls = [ls]
        self.lines(cx, cy, ls, size)
        if max(tw(l, size) for l in ls) > rx * 1.55:
            self.warn.append(f"ellipse text wide: {ls}")

    def diamond(self, cx, cy, w, h, ls, size=13):
        self.add(f'<path d="M{cx},{cy-h/2} L{cx+w/2},{cy} L{cx},{cy+h/2} L{cx-w/2},{cy} Z" fill="white" stroke="{INK}" stroke-width="1.5"/>')
        if isinstance(ls, str):
            ls = [ls]
        self.lines(cx, cy, ls, size)
        if max(tw(l, size) for l in ls) > w * 0.62:
            self.warn.append(f"diamond text wide: {ls}")

    def actor(self, cx, y, name, size=15):
        s = INK
        self.add(f'<circle cx="{cx}" cy="{y+9}" r="9" fill="white" stroke="{s}" stroke-width="1.5"/>')
        self.add(f'<path d="M{cx},{y+18} L{cx},{y+46} M{cx-16},{y+27} L{cx+16},{y+27} M{cx},{y+46} L{cx-13},{y+66} M{cx},{y+46} L{cx+13},{y+66}" stroke="{s}" stroke-width="1.5" fill="none"/>')
        for i, l in enumerate(name if isinstance(name, list) else [name]):
            self.text(cx, y + 84 + i * size * 1.2, l, size, bold=False)

    def save(self, path, title=""):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}">\n<title>{escape(title)}</title>\n'
                '<defs>'
                f'<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
                f'<marker id="arrs" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M10,0 L0,5 L10,10 z" fill="{INK}"/></marker>'
                f'<marker id="open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10" fill="none" stroke="{INK}" stroke-width="1.5"/></marker>'
                f'<marker id="tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="white" stroke="{INK}" stroke-width="1.3"/></marker>'
                '</defs>\n<rect width="100%" height="100%" fill="white"/>\n')
        open(path, "w").write(head + "\n".join(self.o) + "\n</svg>\n")
        for w in self.warn:
            print(f"  WARN {path}: {w}")
