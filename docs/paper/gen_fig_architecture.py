"""Simple architecture diagram for the IEEE paper (Fig. 1). Run: python3 gen_fig_architecture.py"""
import subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "report" / "figures"))
import svglib
from svglib import Svg

svglib.FONT = "Times New Roman, Times, serif"
INK, LIGHT = "#000000", "#F0F0F0"
FS = 23          # at 3.4 in column width: 680 units -> 3.4 in, so 23 units = 8.3 pt
SW = 2

s = Svg(680, 560)
def box(x, y, w, h, ls, bold_first=True, fill="white", dash=None):
    s.rect(x, y, w, h, fill=fill, stroke=INK, sw=SW, dash=dash, r=3)
    s.lines(x + w / 2, y + h / 2, ls, FS, bold_first=bold_first, check=w - 10)

# browser
box(10, 10, 410, 96, ["Browser client", "React app: camera, microphone,", "5-step flow"])
# arrows browser <-> back end
s.line([(110, 106), (110, 160)], sw=SW)
s.text(122, 140, "images, audio", FS, anchor="start", italic=True)
s.line([(360, 160), (360, 106)], sw=SW)
s.text(348, 140, "decision", FS, anchor="end", italic=True)
# back end group
s.rect(10, 160, 410, 390, fill=LIGHT, stroke=INK, sw=SW, r=3)
s.text(215, 192, "FastAPI back end", FS, bold=True)
s.text(215, 218, "(Hugging Face Spaces)", FS)
box(25, 236, 185, 76, ["Document OCR"], bold_first=False, fill="white")
box(220, 236, 185, 76, ["Face match", "(YuNet + SFace)"], bold_first=False)
box(25, 326, 185, 76, ["Voice match", "(ECAPA-TDNN)"], bold_first=False)
box(220, 326, 185, 76, ["AI call", "(Whisper STT)"], bold_first=False)
# scores bus
s.line([(117, 402), (117, 426), (312, 426)], arrow=False, sw=SW)
s.line([(312, 402), (312, 426)], arrow=False, sw=SW)
s.line([(215, 426), (215, 448)], sw=SW)
s.text(228, 440, "scores", FS, anchor="start", italic=True)
box(25, 452, 380, 76, ["Decision engine"], bold_first=False)
# external
box(480, 250, 190, 140, ["Gemini API", "(external)", "OCR and question", "phrasing"])
s.line([(420, 320), (480, 320)], sw=SW)
box(480, 430, 190, 120, ["Database", "(Neon Postgres)", "sessions,", "audit log"])
s.line([(420, 490), (480, 490)], sw=SW)
s.save(str(HERE / "fig_architecture_simple.svg"), "OpenKYC system architecture")
subprocess.run(["rsvg-convert", "-w", "1800", "-b", "white", str(HERE / "fig_architecture_simple.svg"),
                "-o", str(HERE / "fig_architecture_simple.png")], check=True)
