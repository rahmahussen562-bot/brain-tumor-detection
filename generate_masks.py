#!/usr/bin/env python3
r"""generate_masks.py - Weak intensity-based pseudo-mask generator.

=============================================================================
READ THIS FIRST - WHAT THESE MASKS ARE, AND ARE NOT
=============================================================================
This script applies Gaussian blur + Otsu thresholding + morphology to isolate
the BRIGHT REGION of each scan (largest bright blob = brain / hyperintense
tissue). The output is a *weak, heuristic pseudo-mask*.

It is NOT a tumor segmentation label. Otsu thresholding cannot distinguish a
tumor from healthy bright tissue (skull, grey/white matter, vessels). Treating
these masks as ground truth is scientifically invalid, and:

  * Training an Attention U-Net on them teaches it to imitate a threshold rule.
  * Any Dice/IoU measured against these masks is CIRCULAR (model vs. the
    heuristic that produced its own labels) and means nothing about tumor
    delineation. It must NOT be reported as a tumor-segmentation result.

Legitimate uses: weak-label PRE-training, skull-strip / brain-region ROI, data
exploration. Any model pre-trained on these MUST be fine-tuned and validated on
REAL masks (e.g. BraTS, or hand-annotated clinician masks) before a single
Dice/IoU number is quoted anywhere, especially in a thesis or paper.
=============================================================================

Usage:
    python generate_masks.py
    python generate_masks.py --source "D:\...\MRI &CT NEW" --target "D:\...\out"
    python generate_masks.py --limit 20      # quick test on the first 20 images
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

DEFAULT_SOURCE = Path(r"D:\Gradeproject\Datasets\MRI &CT NEW")
DEFAULT_TARGET = Path(r"D:\Gradeproject\Datasets\MRI_Segmentation_Auto")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

NOTICE = (
    "WEAK PSEUDO-MASKS - NOT TUMOR GROUND TRUTH.\n"
    "These masks were produced by Gaussian blur + Otsu thresholding + morphology\n"
    "(largest bright blob). Otsu cannot localise a tumor; it captures bright\n"
    "tissue indiscriminately. Do NOT treat these as tumor labels. Any Dice/IoU\n"
    "measured against them is circular and is NOT a valid segmentation result.\n"
    "Use only for weak-label pre-training or brain-region ROI; validate any\n"
    "resulting model on REAL masks before quoting any metric.\n"
)


def make_weak_mask(gray: np.ndarray, min_area_frac: float = 0.005) -> np.ndarray | None:
    """Return a uint8 {0,255} bright-region mask, or None if nothing plausible.

    Steps: blur -> Otsu -> open/close -> keep largest component -> fill holes.
    """
    g = cv2.GaussianBlur(gray, (5, 5), 0)
    _, th = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, k, iterations=1)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, k, iterations=2)

    n, lab, stats, _ = cv2.connectedComponentsWithStats(th, connectivity=8)
    if n <= 1:
        return None
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = np.where(lab == largest, 255, 0).astype(np.uint8)

    if mask.sum() < min_area_frac * mask.size * 255:      # too small -> unreliable
        return None

    # fill interior holes (flood the background from a corner, invert)
    ff = mask.copy()
    h, w = mask.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, pad, (0, 0), 255)
    mask = mask | cv2.bitwise_not(ff)
    return mask


def _safe_stem(path: Path, source: Path) -> str:
    """Unique, collision-free name from the file's path relative to source.

    Includes the ORIGINAL extension in the name so that same-named files with
    different extensions (e.g. img.jpg and img.png) do not collide and overwrite
    each other in the output folders."""
    rel = path.relative_to(source)
    name = "_".join(rel.with_suffix("").parts) + "_" + rel.suffix.lower().lstrip(".")
    return name.replace(" ", "_").replace("&", "and")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate WEAK bright-region pseudo-masks "
                                             "(NOT tumor ground truth).")
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    ap.add_argument("--limit", type=int, default=0, help="process only the first N images")
    ap.add_argument("--min-area-frac", type=float, default=0.005,
                    help="reject masks smaller than this fraction of the image")
    args = ap.parse_args()

    print("=" * 74)
    print(" WEAK PSEUDO-MASK GENERATOR  (Otsu bright-region; NOT tumor ground truth)")
    print(" Any Dice/IoU from a model trained on these is CIRCULAR and invalid.")
    print("=" * 74)

    if not args.source.exists():
        print(f"[ERROR] source not found: {args.source}")
        return 1

    img_dir = args.target / "images"
    mask_dir = args.target / "masks"
    img_dir.mkdir(parents=True, exist_ok=True)
    mask_dir.mkdir(parents=True, exist_ok=True)
    (args.target / "NOTICE.txt").write_text(NOTICE, encoding="utf-8")

    files = sorted(p for p in args.source.rglob("*")
                   if p.is_file() and p.suffix.lower() in IMAGE_EXTS
                   and p.name.lower() != "segmentation.png")   # skip the stray file
    if args.limit > 0:
        files = files[:args.limit]

    total = len(files)
    print(f"[scan] {total} candidate images under {args.source}")
    if total == 0:
        print("[done] nothing to process.")
        return 0

    processed = skipped = errors = 0
    for i, path in enumerate(files, 1):
        try:
            gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if gray is None:
                skipped += 1
                print(f"  [skip] unreadable: {path}")
                continue
            mask = make_weak_mask(gray, args.min_area_frac)
            if mask is None:
                skipped += 1
                continue
            stem = _safe_stem(path, args.source)
            # dimensions preserved; paired identical stems in images/ and masks/
            cv2.imwrite(str(img_dir / f"{stem}.png"), cv2.imread(str(path)))
            cv2.imwrite(str(mask_dir / f"{stem}.png"), mask)
            processed += 1
            if args.limit or i % 200 == 0:
                print(f"  [{i}/{total}] {stem}.png  (mask covers "
                      f"{100.0 * mask.mean() / 255:.1f}% of the frame)")
        except Exception as exc:
            errors += 1
            print(f"  [error] {path}: {type(exc).__name__}: {exc}")

    print("-" * 74)
    print(f"[summary] processed={processed}  skipped={skipped}  errors={errors}  "
          f"of {total}")
    print(f"[dest] images -> {img_dir}")
    print(f"[dest] masks  -> {mask_dir}")
    print(f"[dest] notice -> {args.target / 'NOTICE.txt'}")
    print("=" * 74)
    print(" REMINDER: these are WEAK pseudo-masks. Do not report a Dice/IoU from a")
    print(" model trained on them as tumor-segmentation performance. Validate on")
    print(" REAL masks (BraTS or hand-annotated) before quoting any metric.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
