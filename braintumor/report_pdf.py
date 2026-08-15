"""braintumor/report_pdf.py - Export the structured clinical report plus the four
MRI panels (Original, Grad-CAM, Segmentation, Overlay) as a downloadable PDF.

Uses ``fpdf2`` when available (cleaner typography); otherwise falls back to a
PIL-rendered multi-page PDF, so the feature works with zero extra dependencies
because Pillow is always installed. ``build_report_pdf`` returns raw PDF bytes,
ready for ``st.download_button``.
"""
from __future__ import annotations

import io
from typing import Dict

import numpy as np


def _to_pil(x):
    """Coerce a PIL image / ndarray / PNG bytes into an RGB PIL image (or None)."""
    from PIL import Image
    if x is None:
        return None
    if isinstance(x, Image.Image):
        return x.convert("RGB")
    if isinstance(x, (bytes, bytearray)):
        return Image.open(io.BytesIO(bytes(x))).convert("RGB")
    arr = np.asarray(x)
    if arr.dtype != np.uint8:
        a = arr.astype(np.float32)
        rng = float(a.max() - a.min())
        a = (a - a.min()) / (rng + 1e-8) * 255.0 if rng > 0 else a
        arr = a.astype(np.uint8)
    if arr.ndim == 2:
        return Image.fromarray(arr).convert("RGB")
    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = np.repeat(arr, 3, axis=2)
    return Image.fromarray(arr[..., :3]).convert("RGB")


def _strip_md(text: str) -> str:
    import re
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)     # drop bold markers
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)  # drop blockquote markers
    return text


def build_report_pdf(report_text: str, images: Dict[str, object]) -> bytes:
    """Return PDF bytes: page 1 = the clinical report text, page 2 = the four
    imaging panels in a 2x2 grid. ``images`` maps panel title -> PIL / ndarray /
    PNG bytes. Any count renders; the first four are laid out on the grid."""
    try:
        return _fpdf_pdf(report_text, images)
    except Exception:
        return _pil_pdf(report_text, images)


def _fpdf_pdf(report_text: str, images: Dict[str, object]) -> bytes:
    from fpdf import FPDF                              # fpdf2

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, "AdaptiveScan - AI-Assisted MRI Brain Report", ln=1)
    pdf.set_font("Helvetica", "", 10)
    for line in _strip_md(report_text).splitlines():
        pdf.multi_cell(0, 5, line if line.strip() else " ")

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Imaging panels", ln=1)
    w, h, pad, x0, y0 = 88.0, 70.0, 6.0, 15.0, 25.0
    for i, (title, img) in enumerate(list(images.items())[:4]):
        pil = _to_pil(img)
        if pil is None:
            continue
        col, row = i % 2, i // 2
        x = x0 + col * (w + pad)
        y = y0 + row * (h + 16)
        pdf.set_xy(x, y)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(w, 5, str(title), ln=2)
        buf = io.BytesIO(); pil.save(buf, format="PNG"); buf.seek(0)
        pdf.image(buf, x=x, y=y + 6, w=w, h=h)
    out = pdf.output(dest="S")
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


def _pil_pdf(report_text: str, images: Dict[str, object]) -> bytes:
    import textwrap

    from PIL import Image, ImageDraw, ImageFont

    W, H, M = 1240, 1754, 70                          # A4 @ ~150 dpi
    try:
        font = ImageFont.truetype("arial.ttf", 20)
        bold = ImageFont.truetype("arialbd.ttf", 26)
    except Exception:
        font = ImageFont.load_default()
        bold = font
    pages = []

    # ---- report text page(s) ----
    page = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(page)
    d.text((M, 30), "AdaptiveScan - AI-Assisted MRI Brain Report", fill="black", font=bold)
    y = 90
    for raw in _strip_md(report_text).splitlines():
        for line in (textwrap.wrap(raw, width=92) or [""]):
            if y > H - M:
                pages.append(page)
                page = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(page)
                y = M
            d.text((M, y), line, fill="black", font=font)
            y += 26
    pages.append(page)

    # ---- 2x2 imaging panel page ----
    grid = Image.new("RGB", (W, H), "white"); dg = ImageDraw.Draw(grid)
    dg.text((M, 30), "Imaging panels", fill="black", font=bold)
    cell_w, cell_h = (W - 3 * M) // 2, (H - 260) // 2
    for i, (title, img) in enumerate(list(images.items())[:4]):
        pil = _to_pil(img)
        if pil is None:
            continue
        col, row = i % 2, i // 2
        cx = M + col * (cell_w + M)
        cy = 110 + row * (cell_h + 40)
        thumb = pil.copy(); thumb.thumbnail((cell_w, cell_h - 30))
        dg.text((cx, cy), str(title), fill="black", font=font)
        grid.paste(thumb, (cx, cy + 26))
    pages.append(grid)

    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:])
    return buf.getvalue()
