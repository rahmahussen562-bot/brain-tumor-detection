"""Crop live-application screen-recording frames into thesis figures.

Source: two screen recordings of the deployed AdaptiveScan application, both
produced by this project, so there is no third-party licensing question.
Browser chrome and the Streamlit developer toolbar are cropped away; nothing
else is altered. Frames are upscaled with Lanczos so UI text stays legible at
page width, and given a hairline border so the crop reads as a screenshot.

Crop boxes are absolute pixel coordinates in the source frame.
Generation 1 frames are 1274x1286 (sidebar ends x=330).
Generation 2 frames are 1280x1360 (sidebar ends x=339, chrome ends y=145).
"""
import subprocess
from pathlib import Path
from PIL import Image, ImageOps

G = Path("/sessions/loving-fervent-bohr/mnt/Gradeproject")
V1 = G / "Screen Recording 2026-07-14 104539.mp4"
V2 = G / "Screen Recording 2026-07-21 124602.mp4"
SRC = Path("/sessions/loving-fervent-bohr/mnt/outputs/shots")
OUT = Path("/tmp/figs")
SRC.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

# name -> (video, timestamp, crop box, scale, note)
JOBS = {
    # ---- generation 1: meningioma case, intensity-fallback segmenter -------
    "shot_pipeline_output": (V1, 36, (330, 395, 1274, 1185), 1.55, "four-panel output"),
    "shot_gradcam_view":    (V1, 40, (330, 560, 1274, 1120), 1.55, "Grad-CAM overlay"),
    "shot_clinical_report": (V1, 74, (330, 60, 1274, 1010), 1.55, "structured report"),
    "shot_probabilities":   (V1, 112, (330, 60, 1274, 900), 1.55, "per-class probabilities"),
    "shot_copilot":         (V1, 148, (330, 60, 1274, 560), 1.55, "AI co-pilot"),
    "shot_retrain_queue":   (V1, 40, (8, 455, 330, 1185), 2.30, "admin retraining queue"),
    # ---- generation 2: glioma case, adaptive-MedSAM segmenter -------------
    "shot_workspace":       (V2, 18, (339, 150, 1280, 660), 1.55, "upload + analysing"),
    "shot_mri_panels":      (V2, 52, (339, 280, 1280, 1355), 1.55, "MRI panels"),
    "shot_brush_canvas":    (V2, 78, (339, 285, 1280, 1215), 1.55, "clinician brush canvas"),
    "shot_reports_tab":     (V2, 116, (339, 150, 1280, 900), 1.55, "reports tab"),
}


def grab(video, ts, dest):
    if dest.exists():
        return
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ts), "-i", str(video),
                    "-frames:v", "1", "-q:v", "2", str(dest)], check=True)


def build(name, video, ts, box, scale, note):
    raw = SRC / f"{'v1' if video is V1 else 'v2'}_t{ts}.png"
    grab(video, ts, raw)
    im = Image.open(raw).convert("RGB")
    box = (box[0], box[1], min(box[2], im.width), min(box[3], im.height))
    im = im.crop(box)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    im = ImageOps.expand(im, border=2, fill="#9aa5b5")
    im.save(OUT / f"{name}.png")
    print(f"  {name}.png  {im.size}  ({note})")


if __name__ == "__main__":
    print("building application screenshots:")
    for n, spec in JOBS.items():
        build(n, *spec)
    print("done.")
