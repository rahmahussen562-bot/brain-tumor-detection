# AdaptiveScan — Project & Business Showcase Website

The public-facing site for **AdaptiveScan**, built for the graduation defense and
for sharing by QR code. This is *not* the AdaptiveScan application — it is the
showcase that explains it, introduces the team, and hands a visitor the app, the
paper, and the code in one tap.

**Hosted preview (live now):**
https://claude.ai/code/artifact/1370de69-0aa3-4ce2-b7b2-863e35fff67e

**Production:** not yet deployed. One command publishes it:

```bash
./scripts/deploy.sh          # Windows: .\scripts\deploy.ps1
```

then a one-time Vercel import. After that the production URL is permanent and every
future change redeploys to it. See [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md).

---

## Run it

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # production build → dist/
npm run preview    # serve dist/ → http://localhost:4173
```

Node 18+. The QR script additionally needs Python 3 with `qrcode` and
`opencv-python-headless`.

---

## Documents

| File | What's in it |
| --- | --- |
| [`SHOWCASE_BRAND_SYSTEM.md`](SHOWCASE_BRAND_SYSTEM.md) | Colour, type, spacing, shape, buttons, image and QR treatment |
| [`SHOWCASE_CONTENT.md`](SHOWCASE_CONTENT.md) | Every word on the site, with a verification mark against each claim |
| [`SHOWCASE_LINKS.md`](SHOWCASE_LINKS.md) | Every destination, how it was verified, what is still missing |
| [`QR_INVENTORY.md`](QR_INVENTORY.md) | The six QR codes, their encoded URLs, and their validation status |
| [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) | Exact Vercel settings, deploy steps, how the URL stays stable, QA results |

---

## Adding the assets that are still missing

Everything below slots in without touching the layout.

### Demo videos

Put `demo-success.mp4` and `demo-clinician-refinement.mp4` in `public/demos/`
(poster frames as matching `.jpg` files). The page detects them at load and swaps
the designed poster plate for a real player. Encoding recipe is in
`SHOWCASE_CONTENT.md`.

```bash
cp success.mp4     public/demos/demo-success.mp4
cp refinement.mp4  public/demos/demo-clinician-refinement.mp4
./scripts/deploy.sh "Add demo recordings"
```

Same production URL, same main QR.

### Application screenshots

Put the eight PNGs in `public/screens/` using the filenames listed in
`SHOWCASE_CONTENT.md`, then add them to the `GALLERY` array in `src/main.js`.
Capture them from the running app and change nothing — no retouched predictions,
confidence values, masks, or measurements.

### Team photos, portfolios, and CVs

Edit the `TEAM` array at the top of `src/main.js`:

```js
{ name: 'Habiba Emam', role: 'Her real title',
  photo: '/img/team-habiba.jpg',
  portfolio: 'https://…',              // renders "View portfolio"
  cv: '/team/cv/habiba-emam-cv.pdf' }  // renders "View CV" when there is no portfolio
```

Each card shows exactly one call to action: the portfolio if there is one,
otherwise the CV. A member with neither shows no button — never a dead or
placeholder control. `photo: null` renders a typographic monogram tile, never an
AI-generated portrait. Photos go in `public/img/` as portrait JPEGs, 640 × 800 or
larger; CVs go in `public/team/cv/` as PDFs.

---

## How the content is organised

All copy and data live in **`src/main.js`** — team, gallery, workflow steps, demos,
QR cards. The HTML holds structure and the static prose sections; the JS renders
everything that repeats. Change a fact in one place and it changes on the page.

`src/styles.css` is the whole design system as CSS custom properties. Every colour,
size, space, and radius on the site resolves to a token defined at the top of that
file.

---

## Quality

```bash
npm run preview        # in one terminal
node scripts/qa.mjs    # in another
```

Runs the site at 375 / 768 / 1440 and checks horizontal overflow, broken images,
console errors, failed requests, tap-target sizes, the lightbox (mouse and
keyboard), the mobile menu, alt text, accessible names, heading order, focus order,
WCAG AA contrast, every in-page anchor, and every internal and external link.
Screenshots land in `qa/`.

It also checks every team card for exactly one working destination, asserts that
each CV filename matches the member linking it, confirms both demo slots render a
complete frame, and scans the rendered text for leaked phone numbers or emails.

Current status: **39 pass · 7 warn · 0 fail.** Five warnings are external hosts the
sandbox cannot reach (verified separately — see `SHOWCASE_LINKS.md`); two are the
team members for whom no portfolio and no CV exists.

---

## QR codes

```bash
npm run qr                                    # regenerate with the current origin
npm run qr -- https://your-production-domain  # regenerate against a real domain
```

Every code is rasterised and put through an actual optical decoder before its file
is written, so a code on disk has always been read back by a scanner. The generator
cannot encode `localhost` or a preview URL — the origin is a single constant or a
command-line argument.

---

## Stack

Vite, vanilla JavaScript, one stylesheet. No framework and no runtime dependency:
about 21 kB gzipped of HTML, CSS, and JS. Typefaces are self-hosted from
`@fontsource`, so the page makes **no third-party request at all** and renders
correctly on filtered conference wi-fi.

---

## A note on what is not here

No fabricated application interface, no AI-generated portrait, no guessed URL, no
invented DOI or acceptance status, and no metric that does not trace back to the
manuscript or to the project's own figures. Where an asset is missing, the page
says so plainly instead of filling the gap. `SHOWCASE_CONTENT.md` marks the
provenance of every claim.

AdaptiveScan is a research and educational framework and is not a certified medical
device.
