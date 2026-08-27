#!/usr/bin/env python3
"""
AdaptiveScan showcase — QR generator.

Produces brand-consistent, high-resolution SVG QR codes into public/qr/.
Vector output: infinitely scalable for print (posters, slides, handouts).

Usage
-----
    python scripts/generate_qr.py                      # uses SITE_ORIGIN below
    python scripts/generate_qr.py https://your.domain  # regenerate site QRs

Every QR is decoded back from the rendered matrix before it is written, so a
file only lands on disk if it actually encodes the intended URL.
"""

import sys
import os
import json
import qrcode
from qrcode.constants import ERROR_CORRECT_Q

# --- Stable, verified destinations -------------------------------------------------
LIVE_APP = "https://brain-tumor-detection-b3zyyxbacegvonwnh2mk8k.streamlit.app/"
GITHUB = "https://github.com/rahmahussen562-bot/brain-tumor-detection"

# Production origin. Replace via CLI argument once the Vercel domain exists.
SITE_ORIGIN = "https://adaptivescan.vercel.app"

INK = "#0B2038"   # deep navy — module colour
PAPER = "#FFFFFF"  # quiet zone / background

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "qr")


def render_svg(data: str, box: int = 10, border: int = 4) -> str:
    """Render a QR matrix as a compact, crisp SVG path."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, box_size=box, border=border)
    qr.add_data(data)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    size = (n + border * 2) * box

    # One path, run-length merged horizontally: small files, no seams between modules.
    parts = []
    for y, row in enumerate(matrix):
        x = 0
        while x < n:
            if row[x]:
                run = 1
                while x + run < n and row[x + run]:
                    run += 1
                px = (x + border) * box
                py = (y + border) * box
                parts.append(f"M{px} {py}h{run * box}v{box}h-{run * box}z")
                x += run
            else:
                x += 1

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}" shape-rendering="crispEdges" role="img">'
        f"<title>QR code</title>"
        f'<rect width="{size}" height="{size}" fill="{PAPER}"/>'
        f'<path fill="{INK}" d="{"".join(parts)}"/>'
        f"</svg>"
    )


def decode(data: str, box: int = 10, border: int = 4) -> str:
    """
    Rasterise the exact matrix we are about to write and run a real optical
    decode over it. This is what makes a PASS in QR_INVENTORY.md meaningful:
    the string below came out of a scanner, not out of our own encoder.
    """
    import numpy as np
    import cv2

    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, box_size=box, border=border)
    qr.add_data(data)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    side = (n + border * 2) * box

    img = np.full((side, side), 255, dtype=np.uint8)
    for y, row in enumerate(matrix):
        for x, on in enumerate(row):
            if on:
                py, px = (y + border) * box, (x + border) * box
                img[py:py + box, px:px + box] = 0

    decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return decoded


def main() -> None:
    origin = (sys.argv[1] if len(sys.argv) > 1 else SITE_ORIGIN).rstrip("/")

    targets = {
        "qr-app.svg": LIVE_APP,
        "qr-github.svg": GITHUB,
        "qr-paper.svg": f"{origin}/paper/ActiveClinician.pdf",
        "qr-demos.svg": f"{origin}/#demos",
        "qr-adaptivescan-showcase.svg": f"{origin}/",
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}

    for name, url in targets.items():
        scanned = decode(url)
        if scanned != url:
            raise SystemExit(f"FAIL {name}: scanner read {scanned!r}, expected {url!r}")
        svg = render_svg(url)
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as fh:
            fh.write(svg)
        manifest[name] = {"url": url, "scanned": scanned, "validation": "PASS"}
        print(f"  PASS  {name:34s} -> {scanned}")

    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump({"origin": origin, "codes": manifest}, fh, indent=2)

    print(f"\n{len(targets)} QR codes written to public/qr/ (origin: {origin})")


if __name__ == "__main__":
    main()
