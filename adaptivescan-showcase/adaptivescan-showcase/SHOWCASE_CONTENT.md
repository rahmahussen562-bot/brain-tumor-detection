# AdaptiveScan Showcase — Final Copy

Every word on the site, in page order, so the business message can be reviewed
independently of the interface.

**Language:** English. **Tone:** simple, premium, human, business-first, medically
responsible.

**Verification key:**
✅ verified against a supplied project file or a live URL that was opened
⚠️ supplied by the client and used as given, not independently verifiable here
🟡 awaiting an asset or a URL

---

## Header

Brand: **AdaptiveScan**
Nav: How it works · Product · Demos · Research · Team · Explore
CTA: **Launch app** → live Streamlit app ✅

---

## 1. Hero

> GRADUATION PROJECT · 2026 · POWERED BY TECHTENS

# AdaptiveScan

**Smarter brain MRI support. Built around people.**

> AdaptiveScan helps healthcare teams turn brain MRI analysis into a clearer, faster, and more connected clinical workflow.

> Our mission is to support hospitals and patients by reducing avoidable workflow delays, strengthening clinical review, and keeping expert knowledge useful beyond a single case.

**Built for hospitals. Designed around clinicians. Created for patients.**

Buttons: `View live app` · `Watch demo` · `Read our research`

Disclaimer line:
> AdaptiveScan is a research and educational framework, not a certified medical device. Every output requires confirmation by a qualified clinician. ✅ *(wording follows the project README's own disclaimer)*

**Hero visual** — a real coronal T1 brain MRI slice from the public benchmark
corpus the project is evaluated on, presented as a labelled specimen plate. ✅

Plate caption:
> **Brain MRI slice** — public benchmark corpus. AdaptiveScan reads one slice at a time and returns a category, evidence, a boundary, and a report for a clinician to confirm.

> **Note.** No fabricated application interface appears anywhere on this site. The
> hero shows a genuine MRI slice, explicitly labelled as a specimen plate rather
> than as product output.

---

## 2. Powered by TechTens

# Powered by TechTens

**Six engineers. One shared mission.**

> We combined AI, medical imaging, software engineering, data systems, and human-centered design to create one connected solution.

---

## 3. Our team

Card format: photo (or monogram) · name · discipline · **one call to action**

Every card carries exactly one destination. Portfolio wins where one exists;
otherwise the member's own CV, served from this site as a PDF in a new tab. There
are no placeholder links, no "coming soon", and no dead buttons anywhere.

| Name | Discipline shown | Photo | Call to action |
| --- | --- | --- | --- |
| Habiba Emam | TechTens · AdaptiveScan | 🟡 monogram `HE` | 🟡 none — see below |
| Nouran Anwar Hanfy | AI & Data Analyst ✅ | 🟡 monogram `NA` | ✅ **View portfolio** → `numeric-narrative-hub.lovable.app` |
| Rahma Ahmed Hussein | AI Engineer ✅ | ✅ real photo | ✅ **View portfolio** → `rahma-ai-studio.lovable.app` |
| Rawan Yehia Mohamed | Data Analyst ✅ | 🟡 monogram `RY` | ✅ **View portfolio** → `rawanyehiaismail.lovable.app` |
| Rowan Harby Eissa | TechTens · AdaptiveScan | 🟡 monogram `RH` | 🟡 none — see below |
| Zeinab El-keilany | Healthcare Data Analyst ✅ | 🟡 monogram `ZE` | ✅ **View CV** → `/team/cv/zeinab-el-keilany-cv.pdf` |

Both button styles are identical — same size, weight, border, hover, and tap
target. A "View CV" card is not a lesser card; only the trailing glyph differs (an
outbound arrow for a portfolio, a document mark for a CV).

**Where the disciplines came from.** Each one is taken verbatim from that person's
own supplied CV or their own live portfolio headline. Nobody's role was inferred.

**Where the portfolio URLs came from.** Rahma's was supplied directly. Nouran's and
Rawan's are the "Portfolio" hyperlinks embedded in their own supplied CVs; each was
opened and confirmed to be that person's site before use.

**The CV fallback.** Zeinab El-keilany's `Zeinab_ElKilany_CV.docx` was converted to
PDF and copied to `public/team/cv/zeinab-el-keilany-cv.pdf`. Its first page reads
*"ZEINAB MOHAMED EL KEILANY — Medical Laboratory Scientist | Healthcare Data
Analyst"*, so the file and the card match. `scripts/qa.mjs` asserts that match on
every run.

⚠️ Her CV carries a personal phone number and street address, and the site now
serves it publicly. Please confirm she is happy with that; a redacted copy at the
same path replaces it with no other change.

### 🟡 Two members have no destination

You asked for a CV fallback instead of a "coming soon" button. For two members
there is nothing real to fall back to:

- **Habiba Emam** — the only supplied file is 252 bytes and is a macOS alias stub
  (a `bplist` pointer to *"Habiba Emam Shouman - Resume.pdf"* on an iOS device),
  not a résumé.
- **Rowan Harby Eissa** — no folder exists for her, and a recursive search of both
  connected folders found no file bearing her name.

Rather than invent a link or ship the button you rejected, their cards render with
no call to action. Clean, consistent, and honest about what is known.

### To complete either card

```js
// src/main.js — the TEAM array
{ name: 'Habiba Emam', role: 'Her real title',
  photo: '/img/team-habiba.jpg',
  portfolio: 'https://…',                    // or:
  cv: '/team/cv/habiba-emam-cv.pdf' }
```

Drop the PDF into `public/team/cv/` and the button appears on the next build.
Photos go in `public/img/` as portrait JPEGs, 640 × 800 or larger.

---

## 4. Under the supervision of

# Under the supervision of

**Dr. Gouda Ismail Salama** — Supervisor
Department of Computer Engineering and Artificial Intelligence, Military Technical
College (MTC), Cairo, Egypt. ✅

**Capt. Eng. Omar Mamdoh** — Co-supervisor
Department of Computer Engineering and Artificial Intelligence, Military Technical
College (MTC), Cairo, Egypt. ✅

**Verification.** Both names and the MTC departmental affiliation are printed on
the supplied research paper. Dr. Salama's doctorate is corroborated by his public
MTC research profile. The military rank "Capt. Eng." ⚠️ is used exactly as you
supplied it — it does not appear in any file in the repository, so please confirm
it before the defense.

---

## 5. Why AdaptiveScan exists

# From an MRI scan to a connected clinical workflow

> Brain MRI analysis involves more than making a prediction. Clinicians also need localization, evidence, verification, reporting, and reliable case records. AdaptiveScan connects these steps while keeping the clinician in control.

**Diagram — five stages**

```
01 · SCAN          MRI scan · one slice in
02 · ANALYSIS      Pathway A — Classification · category + visual evidence
                   ⋮ no shared path ⋮
                   Pathway B — Localization · an independent lesion boundary
03 · VERIFICATION  Clinician verification · confirm, or redraw the boundary
04 · REPORT        Report · structured, exportable
05 · RECORD        Case history · kept for next time
```

Legend: Pathway A — classification and evidence · Pathway B — independent
localization · Clinician-verified output · Deliberate separation between the two
pathways.

The separation is the point, and it is faithful to the project's real architecture
figure. ✅

---

## 6. Who we serve

# Two audiences, one workflow

### Healthcare institutions

- A connected workflow instead of separate, disconnected tools
- Structured case records that stay readable long after the review
- Clinician verification recorded as part of the case, not alongside it
- Reporting support that turns a finished review into a shareable document
- Expert feedback that is preserved and reusable rather than discarded

**Turn separate analysis steps into one traceable workflow.**

### Patients

- AI assistance that a clinician supervises at every step
- Reports written in a consistent, structured form
- Case information that stays connected from one visit to the next
- A clearer review process behind the scenes, for the people reading your scan

**Technology that supports the clinical team without replacing clinical judgment.**

> No clinical outcome, time saving, or diagnostic benefit is claimed anywhere in
> this section. Every line describes a workflow property, not a medical result.

---

## 7. What makes AdaptiveScan different

**Connected workflow** — Analysis, verification, reporting, and records in one process.

**Clinician in control** — AI outputs can be reviewed and corrected.

**Independent evidence** — Classification and localization are not forced through one dependent attention path.

**Adaptive feedback** — Verified corrections are preserved and can support future refinement.

---

## 8. Inside AdaptiveScan

> Every image below comes from the AdaptiveScan project itself — the architecture it was built to, the corpus it was evaluated on, and the results it reported. Select any panel to enlarge it.

Eight real project artefacts, each opening in a lightbox: ✅

| # | Panel | Caption |
| --- | --- | --- |
| 1 | Two independent pathways | Classification and localization run as separate streams and meet only at the output, so an error in one cannot travel into the other. |
| 2 | The failure this design removes | In a coupled pipeline one attention error corrupts the boundary, the measurements, and the report at once. Decoupling makes that impossible by construction. |
| 3 | The corpus it reads | Sample slices for each of the four categories the system distinguishes — glioma, meningioma, no tumour, and pituitary — from the public benchmark used for evaluation. |
| 4 | A balanced corpus | Case counts per category across the dataset splits — no single class is allowed to dominate the evaluation. |
| 5 | Classifier benchmark | Accuracy and macro F1 across the production model, two fusion variants, and five-fold cross-validation, all on an image-level held-out split. |
| 6 | Where it is right, and where it is not | The full confusion matrix on the held-out test split, in counts and as per-class recall. Every headline figure traces back to this one table. |
| 7 | Accuracy against lesion size | How performance changes as the lesion gets smaller — the honest boundary of what the model can currently resolve. |
| 8 | A negative result, reported | Loss shaping and schedule annealing were tried and did not improve the model. It is published here rather than dropped. |

### The application workflow

> These are the steps a clinician moves through inside the deployed application, in order.

| Step | One-line explanation | Screenshot filename |
| --- | --- | --- |
| MRI upload | A single brain MRI slice enters the workflow. | `01-upload.png` |
| Classification | Four categories: glioma, meningioma, pituitary, no tumour. | `02-classification.png` |
| Probabilities | Per-class confidence shown alongside the prediction. | `03-probabilities.png` |
| Independent segmentation | A lesion boundary produced without the classifier's attention. | `04-segmentation.png` |
| Grad-CAM | Visual evidence for the classification decision — view only. | `05-gradcam.png` |
| Clinician verification | The clinician confirms or rejects what the system proposed. | `06-verification.png` |
| Brush correction | The clinician redraws the boundary directly on the slice. | `07-brush.png` |
| Automated report | A structured report and PDF export from the verified case. | `08-report.png` |

🟡 **Application screenshots are not yet supplied.** No screenshot of the running
application exists anywhere in the repository or in `showcase-assets/`, and
inventing one was not an option. Drop the eight PNGs into `public/screens/` using
the filenames above and add them to the `GALLERY` array in `src/main.js`;
everything else — grid, lightbox, keyboard navigation, captions — already works.

**Capture rule:** preserve every real prediction, confidence value, mask,
measurement, control, and label exactly as the app renders it. Do not retouch a
number.

---

## 9. See AdaptiveScan in action

# See AdaptiveScan in action

> Two recorded cases from the running application — one where the system succeeds on its own, and one where the clinician takes over. Both slots are live; the recordings drop straight in.

### Demo 01 — Successful AI analysis
**A real AdaptiveScan case demonstrating classification and successful lesion segmentation.**
Slot: `public/demos/demo-success.mp4` · poster `demo-success.jpg`

### Demo 02 — Clinician-guided refinement
**A case where the clinician reviews the initial segmentation, corrects the boundary, and stores verified feedback.**
Slot: `public/demos/demo-clinician-refinement.mp4` · poster `demo-clinician-refinement.jpg`

### How the slots behave

🟡 Neither recording has been supplied yet, and the section is nonetheless
complete. Each slot renders a **designed poster plate**: a dark navy frame
carrying the section's own two-rail motif in that demo's accent colour — teal for
the AI-analysis case, green for the clinician-verified one — with a play ring, the
demo title, and the stage of the workflow it covers. It is a finished frame, not a
broken player, and it never implies a frame of the actual recording. A small line
beneath names the file the slot is waiting for.

The page probes for the two files at load. The moment either exists it swaps in a
real HTML5 `<video>` — responsive, `controls`, `preload="none"`, `playsinline`,
poster frame, no autoplay, no sound until the visitor presses play, and only one
video playable at a time.

**Adding them later is a file drop and a redeploy.** No code change, no layout
change, no new production URL, no new QR code:

```bash
cp success.mp4     public/demos/demo-success.mp4
cp refinement.mp4  public/demos/demo-clinician-refinement.mp4
./scripts/deploy.sh "Add demo recordings"
```

**Encoding recommendation:** H.264 MP4, AAC audio, 1280×720, CRF ≈ 23, ≤ 25 MB per
clip. Keep the originals; commit only the web versions.

```bash
ffmpeg -i master.mov -vf scale=1280:-2 -c:v libx264 -crf 23 -preset slow \
       -c:a aac -b:a 128k -movflags +faststart public/demos/demo-success.mp4
ffmpeg -i public/demos/demo-success.mp4 -ss 3 -frames:v 1 -q:v 3 public/demos/demo-success.jpg
```

---

## 10. Our research

# Our research

**Status chip:** MANUSCRIPT · PREPARED FOR DOUBLE-BLIND REVIEW

**Title** (verbatim from the PDF) ✅
> ActiveClinician: Adaptive Human-in-the-Loop Refinement and Localization for Brain Tumor MRI Classification

**Authors** (verbatim from page 1 of the PDF) ✅

- **Rahma Ahmed Hussien · Habbiba Emam · Nouran Anwar**
  Faculty of Computer and Artificial Intelligence · Digilians Initiative / MCIT · Cairo, Egypt
- **Omar Mamdoh · Gouda I. Salama**
  Department of Computer Engineering and AI · Military Technical College (MTC) · Cairo, Egypt

**Summary**
> The paper introduces **ActiveClinician**, a framework that severs the dependency between tumour classification and lesion localization — a failure mode the authors name the *attention cascade* — and keeps every clinician correction as a validated annotation the system can learn from later. Boundaries are prompted from anatomy and image intensity rather than from classifier attention, and a label-noise audit repairs a contaminated subset of the training data before the model is trained.

**Reported figures** ✅ (abstract and Table IV)

| Figure | Value |
| --- | --- |
| Test accuracy | 94.9% |
| Macro F1 | 0.949 |
| Macro AUC | 0.986 |
| Mean pre-correction Dice | 0.88 (up from 0.81) |
| Five-fold cross-validation | 92.75% ± 0.61% |

Source note printed on the page:
> As reported in the manuscript abstract, on a balanced four-class MRI benchmark. Five-fold cross-validation on raw data gives 92.75% ± 0.61%. Mean pre-correction Dice rises from 0.81 to 0.88 with context-bounded prompting. **No venue, DOI, or acceptance is claimed.**

Buttons: `View paper` · `Download PDF` · QR card `Read paper`
PDF served from `/paper/ActiveClinician.pdf`.

### ⚠️ On the research status — please read

The supplied PDF is a complete IEEE-format manuscript whose data-availability
section points to an **anonymised** code repository
(`anonymous.4open.science/r/ActiveClinician-Anonymized`), which is the convention
for a double-blind submission. But the PDF contains **no venue, no submission
date, no acceptance notice, and no DOI**, and nothing in the repository documents
one either.

So the site says exactly what can be proved: *"Manuscript · prepared for
double-blind review"*, with an explicit line stating that no venue, DOI, or
acceptance is claimed. **"Submitted — Under Review" is not used**, because nothing
supplied supports it.

If the paper has in fact been submitted to a named venue, tell me the venue and
date and I will change the chip to `Submitted — Under Review` and name it.

---

## 11. Explore the code

# Explore the code

**Explore the AdaptiveScan source code, architecture, experiments, and implementation.**

`github.com/rahmahussen562-bot/brain-tumor-detection` ✅ *(opened; public, default branch `main`)*

Buttons: `Open GitHub` · `Scan QR`

---

## 12. Try AdaptiveScan

# Try AdaptiveScan

**Explore the deployed AdaptiveScan interface and experience the workflow directly.**

`brain-tumor-detection-b3zyyxbacegvonwnh2mk8k.streamlit.app` ✅

Buttons: `Launch app` · `Scan QR`

---

## 13. Explore AdaptiveScan — QR hub

# Explore AdaptiveScan

> Point a phone camera at any code, or use the button underneath.

| Card | Description | Button |
| --- | --- | --- |
| **Live app** | Open the deployed AdaptiveScan workspace in a browser. | Launch |
| **GitHub repository** | Source code, architecture, and experiments. | View code |
| **Research paper** | The full ActiveClinician manuscript as a PDF. | Read paper |
| **Demo videos** | The two recorded walkthroughs on this page. | Watch |

No "Project Resources" card is present — no verified URL for one was supplied.

---

## 14. Closing

# AdaptiveScan

**Built to support better clinical workflows — from MRI analysis to verified insight.**

**Powered by TechTens**

Buttons: `Launch app` · `Read research` · `Explore GitHub`

---

## 15. Footer

**AdaptiveScan**
Powered by TechTens
Graduation Project — 2026
Supervised at the Military Technical College, Cairo.

Links: App · Research · GitHub · Demos · Team

Legal line:
> AdaptiveScan is a research and educational framework and is not a certified medical device. It must not be used for clinical diagnosis. All predictions, boundaries, and reports require confirmation by a qualified clinician. MRI images shown on this page are drawn from a public research benchmark and do not identify any patient.

---

## What is deliberately absent

Each of these was considered and left out because nothing supplied supports it:

- Any invented DOI, venue, acceptance, or submission date
- Any time saving, throughput, or diagnostic-outcome claim
- Any fabricated application screenshot or mocked-up interface
- Any AI-generated team portrait
- Any guessed portfolio URL or CV file
- Any "coming soon" label or disabled control
- Any fabricated demo footage or a poster implying a frame of a recording
- Any metric not traceable to the manuscript or the project's own figures
- A "Project Resources" QR card with no verified destination
