# AdaptiveScan Showcase — QR Inventory

Six vector QR codes in `public/qr/`. Navy `#0B2038` on white, error-correction
level **Q** (25% recoverable — survives a projector, a printed handout, and a
scuff), 4-module quiet zone, one merged SVG path each.

---

## Validation status

| QR | File | Encoded URL | Validation |
| --- | --- | --- | --- |
| **Main website** | `qr-adaptivescan-showcase.svg` | `https://adaptivescan.vercel.app/` | 🟡 **PENDING** — placeholder origin; regenerate once the domain exists |
| **Live app** | `qr-app.svg` | `https://brain-tumor-detection-b3zyyxbacegvonwnh2mk8k.streamlit.app/` | ✅ **PASS** |
| **GitHub** | `qr-github.svg` | `https://github.com/rahmahussen562-bot/brain-tumor-detection` | ✅ **PASS** |
| **Paper** | `qr-paper.svg` | `https://adaptivescan.vercel.app/paper/ActiveClinician.pdf` | 🟡 **PENDING** — path is correct, origin is a placeholder |
| **Demos** | `qr-demos.svg` | `https://adaptivescan.vercel.app/#demos` | 🟡 **PENDING** — anchor is correct, origin is a placeholder |
| **Hosted preview** *(interim)* | `qr-showcase-preview.svg` | `https://claude.ai/code/artifact/1370de69-0aa3-4ce2-b7b2-863e35fff67e` | ✅ **PASS** |

**PASS** means the rendered matrix was rasterised and put through an actual optical
decoder (OpenCV `QRCodeDetector`), and the string that came back was byte-identical
to the intended URL. The generator refuses to write a file that fails this, so a
code on disk has always been read back by a scanner.

**PENDING** means the code scans perfectly and decodes to exactly the URL shown —
but that URL contains the placeholder origin `adaptivescan.vercel.app`, which does
not exist yet. Three of the six point at destinations that are already live and
permanent; three depend on the production domain.

> The **Live app** and **GitHub** codes point at external, already-stable
> destinations and will never need regenerating. Print them today if you like.

### The interim code

`qr-showcase-preview.svg` encodes a **hosted preview of this exact site** that is
live right now, so you have a scannable main code before the Vercel deploy
happens. It is a single self-contained page — every image, QR, font, and the paper
itself are embedded in it.

Two things to know: the preview is **private until you share it** from the page's
share menu, and the demo videos are not in it (they cannot be, until you supply
them). Once the Vercel domain exists, use `qr-adaptivescan-showcase.svg` instead —
that is the real primary code.

---

## The stability guarantee

Once generated against the production domain, **the main website QR never needs to
change again.** It encodes the Vercel project's production URL, which is bound to
the project rather than to any deployment. Nothing you do to the content can move
it.

| Change | New main QR needed? |
| --- | --- |
| Adding the two demo videos | **No** |
| Adding application screenshots | **No** |
| Adding team photos, portfolios, or CVs | **No** |
| Editing any copy on the page | **No** |
| Any redeploy to the same Vercel project | **No** |
| Renaming the Vercel project | Yes — so don't |
| Adding a custom domain | Yes — so do it *before* generating the codes |
| Deleting and re-importing the project | Yes — so never re-import |

Print it once. It is good for the defense slide, the poster, the brochure, and
every handout after that.

The same holds for the **Paper** code, as long as the file stays at
`/paper/ActiveClinician.pdf`, and for the **Demos** code, as long as the section
keeps the `#demos` anchor. Both are stable by design — the demo recordings drop
into `public/demos/` without touching either.

---

## Making the three PENDING codes PASS

One command, after the Vercel deploy:

```bash
npm run qr -- https://your-production-domain.vercel.app
```

or equivalently:

```bash
python3 scripts/generate_qr.py https://your-production-domain.vercel.app
```

This rewrites all five SVGs, re-runs the optical decode on each, prints a PASS line
per code, and updates `public/qr/manifest.json`. Then rebuild and redeploy:

```bash
npm run build
git add public/qr && git commit -m "Regenerate QR codes against the production domain" && git push
```

After that, update the three PENDING rows above to ✅ **PASS** and record the real
URLs.

---

## Rules the generator enforces

- **Never encodes `localhost`, a preview URL, or an ephemeral deployment link.**
  The origin is a single constant at the top of `scripts/generate_qr.py`, or a
  command-line argument. There is no other way for a URL to get into a code.
- Every payload is optically decoded before its file is written; a mismatch aborts
  the whole run rather than writing a bad code.
- Output is SVG. It scales to a poster or a slide with no resampling.
- `public/qr/manifest.json` records the origin, every encoded URL, and the string
  the decoder actually read back.

---

## Where each code appears on the site

| File | Appears in |
| --- | --- |
| `qr-app.svg` | *Try AdaptiveScan* card · *Explore AdaptiveScan* hub |
| `qr-github.svg` | *Explore the code* card · *Explore AdaptiveScan* hub |
| `qr-paper.svg` | *Our research* aside · *Explore AdaptiveScan* hub |
| `qr-demos.svg` | *Explore AdaptiveScan* hub |
| `qr-adaptivescan-showcase.svg` | Not on the site — this is the code for the defense slide and any printed handout |
| `qr-showcase-preview.svg` | Not on the site — the interim code for the hosted preview, usable today |

Every on-site QR is accompanied by a visible title, a one-line description, and a
tappable button, so a visitor whose camera is uncooperative always has a second
route.

---

## Before the defense

1. Deploy, then run `npm run qr -- https://<domain>` and redeploy.
2. Put `public/qr/qr-adaptivescan-showcase.svg` on the title slide, at **at least
   4 cm square** on a projected slide, with a plain light background behind it.
3. Scan all five with two different phones — one iOS, one Android. A camera app is
   a better test than any script.
4. Confirm each one lands where its caption says it will.
