"""Interactive screenshot capture for the report (Figures 5.1-5.11).

Opens a real Chromium window on the running dev frontend. You drive the app;
press Enter in this terminal to capture each screen when it is showing.
Type 's' + Enter to skip a screen, 'r' + Enter to retake the previous one.

Run (backend on :8000 and frontend on :5173 must be up):
  uv run --no-project --with playwright python docs/report/capture_screenshots.py
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:5173/?theme=light"  # print-friendly light theme
OUT = Path(__file__).parent / "screenshots" / "raw"  # originals; redact_screenshots.py writes redacted copies
SHOTS = [
    ("landing", "Landing screen"),
    ("document", "Document step AFTER the OCR result is shown"),
    ("selfie", "Selfie step with the live camera preview"),
    ("face_result", "Selfie step AFTER the face match result is shown"),
    ("voice", "Voice step AFTER enrolment/verification result"),
    ("call", "AI call while a question is being asked/answered"),
    ("call_summary", "AI call summary screen"),
    ("decision", "Final decision with score breakdown"),
    ("inspector", "Tech Inspector drawer open"),
    ("admin_dashboard", "Admin dashboard (open #/admin, enter admin key)"),
    ("session_drawer", "Admin dashboard with a session drawer open"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", headless=False)
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=2,
            permissions=["camera", "microphone"],
        )
        page = ctx.new_page()
        page.goto(URL)
        i = 0
        while i < len(SHOTS):
            name, hint = SHOTS[i]
            ans = input(f"[{i + 1}/{len(SHOTS)}] {hint} -> Enter to capture {name}.png (s=skip, r=retake previous): ").strip().lower()
            if ans == "r" and i > 0:
                i -= 1
                continue
            if ans != "s":
                page = ctx.pages[-1]
                page.screenshot(path=str(OUT / f"{name}.png"))
                print(f"   saved {name}.png")
            i += 1
        input("Done. Press Enter to close the browser.")
        browser.close()


if __name__ == "__main__":
    main()
