# AdaptiveScan Showcase — Deployment Guide

The site is built, tested, and ready to publish. **I could not publish it for you**:
this build sandbox can read your GitHub repository but is not authorised to push to
it, and `api.vercel.com` is blocked at the network level. No public URL has been
invented — the two commands below are all that stand between here and a live site.

---

## The short version

```bash
# 1. one command, from inside the adaptivescan-showcase folder
./scripts/deploy.sh          # Windows: .\scripts\deploy.ps1

# 2. one-time: import the repo at vercel.com, Root Directory = adaptivescan-showcase

# 3. one command, once the domain exists
npm run qr -- https://<your-production-domain>
./scripts/deploy.sh "Regenerate QR codes against the production domain"
```

After that, **every future change is step 1 only**, and the production URL never
changes again.

---

## Vercel settings

```
Framework:              Vite
Root Directory:         adaptivescan-showcase
Install Command:        npm install
Build Command:          npm run build
Output Directory:       dist
Node.js Version:        20.x  (or 22.x)
Environment Variables:  none

GitHub integration:     Connect rahmahussen562-bot/brain-tumor-detection,
                        production branch = main, auto-deploy on push = ON
Vercel project setup:   ONE project. Import once, never re-import.
                        Production Branch: main (Settings → Git)

How future edits are deployed:   ./scripts/deploy.sh → push → Vercel auto-deploys
                                 to the same production URL
How demo videos are added later: drop the two .mp4 files into public/demos/,
                                 then ./scripts/deploy.sh
Stable URL behavior:             the production URL is fixed at import and never
                                 changes; only preview URLs differ per branch

Deployment Ready:       YES
```

`vercel.json` in this folder already declares the framework, commands, output
directory, clean URLs, and caching/security headers, so Vercel picks most of this
up on its own. The list above is what to confirm in the dashboard.

---

## Step 1 — Push to GitHub

`scripts/deploy.sh` (or `deploy.ps1` on Windows) does the whole thing: builds,
clones `rahmahussen562-bot/brain-tumor-detection`, copies this folder in as
`adaptivescan-showcase/`, commits, and pushes to `main`. It excludes
`node_modules`, `dist`, `qa`, and `artifact` automatically.

```bash
cd adaptivescan-showcase
./scripts/deploy.sh "Add AdaptiveScan showcase website"
```

Or by hand, if you prefer:

```bash
git clone https://github.com/rahmahussen562-bot/brain-tumor-detection.git
cp -r /path/to/adaptivescan-showcase brain-tumor-detection/adaptivescan-showcase
cd brain-tumor-detection/adaptivescan-showcase && rm -rf node_modules dist qa artifact && cd ..
git add adaptivescan-showcase
git commit -m "Add AdaptiveScan showcase website"
git push origin main
```

---

## Step 2 — Import into Vercel, once

1. Sign in at **vercel.com** with the GitHub account that owns the repository.
2. **Add New → Project** → import `rahmahussen562-bot/brain-tumor-detection`.
3. Set **Root Directory** to `adaptivescan-showcase`. Confirm the rest against the
   block above.
4. **Deploy.**

Vercel returns a permanent URL of the form `https://<project-name>.vercel.app`.

> ### This is the rule that matters
>
> **That URL is fixed for the life of the project.** It is bound to the Vercel
> *project*, not to any individual deployment. Every push to `main` builds a new
> deployment and promotes it to that same URL. Content changes, team photos, demo
> videos, screenshots, copy edits — none of them can change it.
>
> The only things that ever change a production URL are renaming the project,
> adding or removing a custom domain, or deleting the project and importing again.
> **Do not re-import.** One project, forever.
>
> Branch and pull-request deploys get their own throwaway preview URLs. Never put
> a preview URL on a QR code, a slide, or a poster.

---

## Step 3 — Point the QR codes at the real domain

```bash
npm run qr -- https://<your-production-domain>
./scripts/deploy.sh "Regenerate QR codes against the production domain"
```

This rewrites the five site QR codes, optically decodes each one to confirm it
reads back byte-for-byte, and updates `public/qr/manifest.json`. Then mark the
Main website, Paper, and Demos rows in `QR_INVENTORY.md` as ✅ PASS.

**Do this once.** After it, `public/qr/qr-adaptivescan-showcase.svg` is your
permanent code for the defense slide, the poster, and the brochure. It never needs
regenerating again — not for demo videos, not for new screenshots, not for copy
changes. Only a QR whose *destination* moves would need a new code, and none of
them move.

---

## Adding the demo videos later

The two slots are already live on the page. Adding the recordings is a file drop:

```bash
cp your-success-recording.mp4          public/demos/demo-success.mp4
cp your-refinement-recording.mp4       public/demos/demo-clinician-refinement.mp4
# optional poster frames, same basenames with .jpg
./scripts/deploy.sh "Add demo recordings"
```

The page probes for those two files at load. When they are absent it renders a
designed poster plate; when they are present it renders a real HTML5 player —
responsive, `controls`, `preload="none"`, `playsinline`, poster frame, muted until
the visitor presses play, and only one video playable at a time. No code change, no
layout change, **no URL change, no QR change.**

Recommended encoding — H.264 MP4, 1280×720, ≤ 25 MB per clip:

```bash
ffmpeg -i master.mov -vf scale=1280:-2 -c:v libx264 -crf 23 -preset slow \
       -c:a aac -b:a 128k -movflags +faststart public/demos/demo-success.mp4
ffmpeg -i public/demos/demo-success.mp4 -ss 3 -frames:v 1 -q:v 3 public/demos/demo-success.jpg
```

Keep the originals somewhere outside the repository; commit only the web versions.

---

## Adding anything else later

| What you want to change | What to do | URL / QR impact |
| --- | --- | --- |
| A team photo | drop `public/img/team-<name>.jpg`, set `photo:` in the `TEAM` array in `src/main.js` | none |
| A portfolio link | set `portfolio:` on that member | none |
| A CV | drop the PDF in `public/team/cv/`, set `cv:` on that member | none |
| Application screenshots | drop PNGs in `public/screens/`, add them to `GALLERY` in `src/main.js` | none |
| Copy anywhere | edit `index.html` or `src/main.js` | none |
| Demo videos | drop files in `public/demos/` | none |

Then `./scripts/deploy.sh` and you are done. In every row of that table the
production URL and the main QR stay exactly as they are.

---

## Local development

```bash
npm install          # once
npm run dev          # http://localhost:5173 with hot reload
npm run build        # production build into dist/
npm run preview      # serve dist/ at http://localhost:4173
npm run qr           # regenerate QR codes
node scripts/qa.mjs  # the full QA pass (needs `npm run preview` running)
```

Node 18+. The QR script also needs Python 3 with `qrcode` and
`opencv-python-headless`.

---

## Project layout

```
adaptivescan-showcase/
├── index.html                  the page
├── src/
│   ├── main.js                 all content data + interactions
│   ├── styles.css              the design system
│   └── fonts.css               self-hosted typefaces
├── public/                     copied verbatim into dist/
│   ├── paper/ActiveClinician.pdf
│   ├── team/cv/                team CVs served as PDFs
│   ├── qr/*.svg                six QR codes + manifest.json
│   ├── img/                    logo mark, MRI plates, project figures, photos
│   ├── demos/                  ← drop demo-success.mp4 / demo-clinician-refinement.mp4
│   ├── screens/                ← drop the eight application screenshots
│   └── favicon.png
├── scripts/
│   ├── deploy.sh / deploy.ps1  build, commit, push
│   ├── generate_qr.py          QR generation + optical validation
│   ├── qa.mjs                  automated QA pass
│   └── build-artifact.mjs      bundles dist/ into one self-contained HTML file
├── vercel.json                 deployment configuration
├── vite.config.js
├── README.md
├── SHOWCASE_BRAND_SYSTEM.md
├── SHOWCASE_CONTENT.md
├── SHOWCASE_LINKS.md
├── QR_INVENTORY.md
└── DEPLOYMENT_GUIDE.md
```

`node_modules/`, `dist/`, `qa/`, and `artifact/` are in `.gitignore`.

---

## Build output

```
dist/index.html                    34.9 kB  │ gzip:  8.7 kB
dist/assets/style-*.css            29.5 kB  │ gzip:  7.0 kB
dist/assets/index-*.js             14.9 kB  │ gzip:  5.8 kB
+ self-hosted fonts, images, QR SVGs, the paper PDF, and one team CV
```

About **22 kB gzipped** of HTML, CSS, and JavaScript. No framework, no runtime
dependency, and **no third-party request at all** — the typefaces are served from
your own origin, so nothing external can slow the page down or fail on venue wi-fi.

Images below the fold are `loading="lazy"`; videos are `preload="none"` and load
nothing until pressed; the hero MRI carries `fetchpriority="high"`.

---

## Why I could not publish it myself

| Step | Result |
| --- | --- |
| `git clone` the repository | ✅ works — the sandbox has read access |
| `git push` to the repository | ❌ `access denied by the git proxy: … is not in this session's authorized repository set` |
| `api.vercel.com` | ❌ no route — the sandbox's egress proxy refuses the host |

Both are environment restrictions, not configuration mistakes. Everything that
does not require those two credentials is finished: the build passes, QA passes,
`vercel.json` is written, the QR pipeline is one command from done, and
`scripts/deploy.sh` performs the push the moment it runs on a machine with your
GitHub credentials.

---

## Alternatives, if Vercel is awkward on the day

The build output in `dist/` is plain static files.

**Netlify** — Base directory `adaptivescan-showcase`, build `npm run build`,
publish `adaptivescan-showcase/dist`. Same stable-URL behaviour: one site, one
domain, every push redeploys to it.

**Cloudflare Pages** — Root directory `adaptivescan-showcase`, build
`npm run build`, output `dist`.

**GitHub Pages** — set `base: '/brain-tumor-detection/'` in `vite.config.js` (it is
currently `'/'`), rebuild, publish `dist/` to `gh-pages`. This changes every
internal path, so regenerate the QR codes against the full Pages URL including the
sub-path.

---

## Deployment Ready: **YES**

- ✅ Production build succeeds, no errors or warnings
- ✅ QA: 46 checks, **39 pass · 7 warn · 0 fail**
- ✅ `vercel.json` written and validated
- ✅ `scripts/deploy.sh` and `deploy.ps1` written
- ✅ Paper served at `/paper/ActiveClinician.pdf`
- ✅ Team CV served at `/team/cv/zeinab-el-keilany-cv.pdf`
- ✅ Demo slots live and future-proof at `public/demos/`
- ✅ QR pipeline generates and optically validates every code
- ✅ No `localhost`, preview URL, or invented domain encoded anywhere

Open, none of it blocking publication:

- 🟡 Portfolio or CV for Habiba Emam and Rowan Harby Eissa
- 🟡 Team photos for five of the six members
- 🟡 The two demo recordings
- 🟡 Eight application screenshots
- 🟡 Three QR codes awaiting the production domain

---

## QA results

`node scripts/qa.mjs` against the production build. **39 pass · 7 warn · 0 fail.**

| Area | Result |
| --- | --- |
| Horizontal scroll at 375 / 768 / 1440 | ✅ None at any viewport |
| Images | ✅ 23/23 load at every viewport |
| Console errors | ✅ None |
| Failed network requests | ✅ None |
| Mobile tap targets ≥ 44px | ✅ All controls |
| Mobile menu | ✅ Opens and closes |
| Lightbox: open, arrows, Escape, focus trap | ✅ |
| Team: 6 cards, no dead or placeholder buttons | ✅ |
| Team: CTA wording is only "View portfolio" / "View CV" | ✅ 4 CTAs |
| Team: no "coming soon" anywhere in the page | ✅ |
| Team: every CV resolves and its filename matches the member | ✅ |
| Demos: two slots, no empty or broken frames | ✅ Poster plates render at full 16:9 |
| Privacy: no phone numbers or emails rendered on the page | ✅ |
| Image alt text, link and button names, heading order | ✅ |
| Keyboard focus order | ✅ Logical |
| Text contrast (WCAG AA) | ✅ All sampled text passes |
| In-page anchors | ✅ 8/8 resolve |
| `/paper/ActiveClinician.pdf` | ✅ HTTP 200, `application/pdf` |
| `/team/cv/zeinab-el-keilany-cv.pdf` | ✅ HTTP 200, `application/pdf` |

**The 7 warnings**

- 5 are external hosts the sandbox cannot reach: `streamlit.app` and `lovable.app`
  are blocked by the egress proxy, and GitHub returns 403 to the automation's user
  agent. All five were verified separately by fetching and reading them — see
  `SHOWCASE_LINKS.md`.
- 2 are Habiba Emam and Rowan Harby Eissa having no destination, because no
  portfolio URL and no usable CV exists for either in any supplied file.

Screenshots from the run are in `qa/`.
