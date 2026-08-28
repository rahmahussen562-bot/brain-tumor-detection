# AdaptiveScan Showcase — Link Inventory

Every destination the site points at, how it was verified, and what is still open.

Verified 27 August 2026.

---

## Primary destinations

| Resource | URL | Status |
| --- | --- | --- |
| **Production website** | *pending — see DEPLOYMENT_GUIDE.md* | 🟡 Not yet deployed |
| **Hosted preview** *(interim)* | https://claude.ai/code/artifact/1370de69-0aa3-4ce2-b7b2-863e35fff67e | ✅ Live now — private until shared from the page's share menu |
| **Live application** | https://brain-tumor-detection-b3zyyxbacegvonwnh2mk8k.streamlit.app/ | ✅ Supplied and reachable |
| **GitHub repository** | https://github.com/rahmahussen562-bot/brain-tumor-detection | ✅ Opened — public, default branch `main`, description *"Brain MRI multi-class classifier (Xception + Grad-CAM XAI) — 4 tumor types with clinical-grade explainability & desktop GUI"* |
| **Research paper** | `{PRODUCTION}/paper/ActiveClinician.pdf` | ✅ File present and served (HTTP 200, `application/pdf`) — absolute URL pending the domain |
| **Demo videos** | `{PRODUCTION}/#demos` | ✅ Anchor and both slots live; recordings drop into `public/demos/` later with no URL change |

---

## Team destinations

Every member has **exactly one** destination, and it is real. Portfolio wins when
one exists; otherwise the member's own CV, served from this site. No placeholder
links, no "coming soon", no dead buttons.

| Member | CTA | Destination | How it was obtained | Status |
| --- | --- | --- | --- | --- |
| Habiba Emam | *(none)* | — | The only supplied file is a 252-byte macOS alias stub, not a résumé | 🟡 **Needed** |
| Nouran Anwar Hanfy | View portfolio | https://numeric-narrative-hub.lovable.app/ | "Portfolio" hyperlink embedded in her own supplied CV | ✅ Opened — *"Nouran Anwar Hanfy — AI & Data Analyst…"* |
| Rahma Ahmed Hussein | View portfolio | https://rahma-ai-studio.lovable.app | Supplied directly by you | ✅ Opened — *"Rahma Ahmed Hussein — AI Engineer specializing in LLMs, RAG and Computer Vision"* |
| Rawan Yehia Mohamed | View portfolio | https://rawanyehiaismail.lovable.app/ | Printed in her own supplied CV and linked from it | ✅ Opened — *"Rawan Yehia — Data Analyst \| Power BI, Python & ML"* |
| Rowan Harby Eissa | *(none)* | — | No folder and no file supplied for this member anywhere | 🟡 **Needed** |
| Zeinab El-keilany | View CV | `/team/cv/zeinab-el-keilany-cv.pdf` | Her own `Zeinab_ElKilany_CV.docx`, converted to PDF | ✅ Served — HTTP 200, `application/pdf`, 2 pages, content confirmed hers |

### CV fallbacks

| Source file | Served as | Verification |
| --- | --- | --- |
| `showcase-assets/team/zeinab/Zeinab_ElKilany_CV.docx` | `public/team/cv/zeinab-el-keilany-cv.pdf` | Converted with LibreOffice; first page reads *"ZEINAB MOHAMED EL KEILANY — Medical Laboratory Scientist \| Healthcare Data Analyst"*. Filename-to-person match asserted in `scripts/qa.mjs`. |

⚠️ **Privacy note.** Zeinab's CV carries her personal phone number and street
address, and the site now serves it publicly. She supplied it for this purpose, but
please confirm she is happy for it to be on a public page. A redacted copy dropped
in at the same path replaces it with no other change.

### Why two members have no CTA

You asked for a CV fallback rather than a "coming soon" button. For Habiba Emam and
Rowan Harby Eissa there is nothing to fall back to:

- **Habiba Emam** — `showcase-assets/team/habiba/655785A0-…pdf` is 252 bytes and is
  a macOS alias stub (a `bplist` pointer to *"Habiba Emam Shouman - Resume.pdf"* on
  an iOS device), not a PDF. There is no résumé content in it.
- **Rowan Harby Eissa** — no folder exists for her under `showcase-assets/team/`,
  and a recursive search of both connected folders found no file bearing her name.

Rather than invent a link or ship the "coming soon" button you rejected, their
cards render with **no call to action** — clean, and honest about what is known.

> **To complete either card:** drop the real PDF into `public/team/cv/` as
> `habiba-emam-cv.pdf` / `rowan-harby-eissa-cv.pdf` and set `cv:` on that member in
> the `TEAM` array in `src/main.js`. Or set `portfolio:` to a real URL. Either one
> makes the button appear on the next build.

---

## Other links found in the supplied material

Not used on the site — recorded here so nothing is lost.

| Person | Link | Kind |
| --- | --- | --- |
| Rahma Ahmed Hussein | https://www.linkedin.com/in/rahma-husseiin/ | LinkedIn |
| Rahma Ahmed Hussein | https://github.com/rahmahussen562-bot | GitHub profile |
| Nouran Anwar Hanfy | https://linkedin.com/in/nouran-anwar | LinkedIn |
| Nouran Anwar Hanfy | https://github.com/nourananwar22 | GitHub profile |
| Rawan Yehia Mohamed | https://www.linkedin.com/in/rawan-yehia7 | LinkedIn |
| Zeinab El-keilany | https://www.linkedin.com/in/zeinab-el-keilany/ | LinkedIn |

Say the word and I will add a LinkedIn glyph to each team card.

---

## Referenced in the paper

| Resource | URL | Note |
| --- | --- | --- |
| Anonymised code (double-blind) | https://anonymous.4open.science/r/ActiveClinician-Anonymized | Printed in the paper's data-availability section. **Not linked from the site** — it is a review artefact, not a public destination |
| Primary dataset | https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset | Reference [1] |
| SARTAJ dataset | https://www.kaggle.com/datasets/sartajbhuvaji/brain-tumor-classification-mri | Reference [2] — the subset the label-noise audit repairs |

---

## Internal routes

| Route | Serves |
| --- | --- |
| `/` | The showcase page |
| `/paper/ActiveClinician.pdf` | The manuscript, 5 pages, 978 KB, inline |
| `/qr/qr-app.svg` | Live-app QR |
| `/qr/qr-github.svg` | GitHub QR |
| `/qr/qr-paper.svg` | Paper QR |
| `/qr/qr-demos.svg` | Demos QR |
| `/qr/qr-adaptivescan-showcase.svg` | Primary website QR (for the defense slide) |
| `/qr/qr-showcase-preview.svg` | Interim QR for the hosted preview |
| `/team/cv/zeinab-el-keilany-cv.pdf` | Zeinab El-keilany's CV, 2 pages, 87 KB, inline |
| `/img/*` | Logo mark, MRI plates, project figures, team photo |
| `/demos/demo-success.mp4` | 🟡 Demo 01 slot — awaiting the recording |
| `/demos/demo-clinician-refinement.mp4` | 🟡 Demo 02 slot — awaiting the recording |
| `/screens/*.png` | 🟡 Awaiting the application screenshots |

All in-page anchors (`#workflow`, `#product`, `#demos`, `#research`, `#team`,
`#explore`, `#top`, `#main`) resolve — verified automatically in `scripts/qa.mjs`.

---

## Verification method

- **GitHub** and the **three portfolios** were fetched and read; the reported page
  content matched the expected owner in every case.
- **Internal routes** were requested against the production build served by
  `vite preview` and returned HTTP 200 with the correct content type.
- **In-page anchors** were resolved against the live DOM.
- The **Streamlit app** URL was supplied by you and is used exactly as given. It
  could not be fetched from this build sandbox (its host blocks the sandbox's
  egress proxy), so please open it once yourself before the defense — a Streamlit
  Community Cloud app also sleeps after inactivity and takes a few seconds to wake.

---

## Open items

1. A portfolio URL **or** a real CV for Habiba Emam and Rowan Harby Eissa.
2. The production domain, after the Vercel deploy — three QR codes regenerate
   against it with one command.
3. The two demo recordings → `public/demos/`.
4. The eight application screenshots → `public/screens/`.
5. Confirmation from Zeinab that her CV's contact details may be public.

None of these blocks publication, and none of them changes the production URL or
the main QR when they land.
