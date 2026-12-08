"""Redact report screenshots: blur every detected face and pixelate listed private regions.

Originals live in docs/report/screenshots/raw/ (git-ignored, never committed).
Redacted copies are written to docs/report/screenshots/.
Config in redact_boxes.json: "_face_detect": [files to auto-blur faces in];\n"name.png": [[x, y, w, h], ...] regions to pixelate; "name.png#bars": solid redaction bars (image pixels).

Run: backend/.venv/bin/python docs/report/redact_screenshots.py
"""

import json
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
RAW = HERE / "screenshots" / "raw"
OUT = HERE / "screenshots"
BOXES = HERE / "redact_boxes.json"
MODEL = HERE.parents[1] / "backend/src/backend/assets/face_detection_yunet_2023mar.onnx"


def pixelate(img, x, y, w, h, block=14):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    roi = img[y0:y1, x0:x1]
    small = cv2.resize(roi, (max(1, (x1 - x0) // block), max(1, (y1 - y0) // block)), interpolation=cv2.INTER_LINEAR)
    img[y0:y1, x0:x1] = cv2.GaussianBlur(cv2.resize(small, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST), (0, 0), block / 2)


def main() -> None:
    boxes = json.loads(BOXES.read_text()) if BOXES.exists() else {}
    for src in sorted(RAW.glob("*.png")):
        img = cv2.imread(str(src))
        H, W = img.shape[:2]
        det = cv2.FaceDetectorYN.create(str(MODEL), "", (W, H), 0.5, 0.3, 5000)
        # Only screens that actually show faces; avoids false positives on UI panels
        _, faces = det.detect(img) if src.name in boxes.get("_face_detect", []) else (None, None)
        n = 0
        for f in faces if faces is not None else []:
            x, y, w, h = map(int, f[:4])
            pad = int(0.35 * max(w, h))
            pixelate(img, x - pad, y - pad, w + 2 * pad, h + 2 * pad, block=max(10, w // 6))
            n += 1
        for x, y, w, h in boxes.get(src.name, []):
            pixelate(img, x, y, w, h, block=36)
        for x, y, w, h in boxes.get(src.name + "#bars", []):  # visible "redacted" bars over hidden text
            cv2.rectangle(img, (x, y), (x + w, y + h), (95, 85, 75), -1, lineType=cv2.LINE_AA)
        cv2.imwrite(str(OUT / src.name), img)
        print(f"{src.name}: {n} face(s), {len(boxes.get(src.name, []))} manual box(es)")


if __name__ == "__main__":
    main()
