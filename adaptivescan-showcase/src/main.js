/* =========================================================================
   AdaptiveScan showcase — data + interactions
   All content lives here so SHOWCASE_CONTENT.md and the page never drift.
   ========================================================================= */
import './styles.css';

/* ---------------------------------------------------------------- links -- */
export const LINKS = {
  app: 'https://brain-tumor-detection-b3zyyxbacegvonwnh2mk8k.streamlit.app/',
  github: 'https://github.com/rahmahussen562-bot/brain-tumor-detection',
  paper: '/paper/ActiveClinician.pdf',
  demos: '#demos',
};

/* ----------------------------------------------------------------- team --
   photo:      real supplied photograph, or null -> typographic monogram tile.
               Never an AI-generated portrait.
   role:       only where a supplied CV or the member's own live portfolio
               states it. Never inferred.
   portfolio:  a URL that has been opened and confirmed to be that person's
               own site. Renders "View portfolio".
   cv:         a real CV file copied into public/team/cv/. Renders "View CV",
               and is used only when no portfolio exists.

   One destination per member, and the portfolio wins when both exist. A member
   with neither renders no call to action at all — never a dead or placeholder
   button. Drop a file into public/team/cv/ or add a URL here and the button
   appears on the next build.
   -------------------------------------------------------------------- */
const TEAM = [
  {
    name: 'Habiba Emam',
    role: 'TechTens · AdaptiveScan',
    photo: '/img/team-habiba.jpg',
    portfolio: null,
    cv: null,
  },
  {
    name: 'Nouran Anwar Hanfy',
    role: 'AI & Data Analyst',
    photo: '/img/team-nouran.jpg',
    portfolio: 'https://numeric-narrative-hub.lovable.app/',
    cv: null,
  },
  {
    name: 'Rahma Ahmed Hussein',
    role: 'AI Engineer',
    photo: '/img/team-rahma.jpg',
    portfolio: 'https://rahma-ai-studio.lovable.app',
    cv: null,
  },
  {
    name: 'Rawan Yehia Mohamed',
    role: 'Data Analyst',
    photo: '/img/team-rawan.jpg',
    portfolio: 'https://rawanyehiaismail.lovable.app/',
    cv: null,
  },
  {
    name: 'Rowan Harby Eissa',
    role: 'TechTens · AdaptiveScan',
    photo: null,
    portfolio: null,
    cv: null,
  },
  {
    name: 'Zeinab El-keilany',
    role: 'Healthcare Data Analyst',
    photo: '/img/team-zainab.jpg',
    portfolio: null,
    cv: '/team/cv/zeinab-el-keilany-cv.pdf',
  },
];

/* -------------------------------------------------------------- gallery --
   Every entry is a real artefact produced by the AdaptiveScan project.
   -------------------------------------------------------------------- */
const GALLERY = [
  {
    src: '/img/fig-architecture.png',
    title: 'Two independent pathways',
    cap: 'Classification and localization run as separate streams and meet only at the output, so an error in one cannot travel into the other.',
    alt: 'Architecture diagram: Pathway A performs classification with a view-only Grad-CAM branch; Pathway B produces a lesion mask through a four-tier localization cascade. The two never connect.',
  },
  {
    src: '/img/fig-attention-cascade.png',
    title: 'The failure this design removes',
    cap: 'In a coupled pipeline one attention error corrupts the boundary, the measurements, and the report at once. Decoupling makes that impossible by construction.',
    alt: 'Side-by-side comparison. Left: a coupled pipeline where one attention error propagates to segmentation, morphometry and the report. Right: a decoupled pipeline where a classifier error stays inside its own pathway.',
  },
  {
    src: '/img/mri-sample-grid.jpg',
    title: 'The corpus it reads',
    cap: 'Sample slices for each of the four categories the system distinguishes — glioma, meningioma, no tumour, and pituitary — from the public benchmark used for evaluation.',
    alt: 'A four-by-four grid of greyscale brain MRI slices, one row per category: glioma, meningioma, no tumour, and pituitary.',
  },
  {
    src: '/img/fig-class-distribution.png',
    title: 'A balanced corpus',
    cap: 'Case counts per category across the dataset splits — no single class is allowed to dominate the evaluation.',
    alt: 'Bar chart of case counts per class across the dataset splits, showing an approximately balanced distribution.',
  },
  {
    src: '/img/fig-benchmark.png',
    title: 'Classifier benchmark',
    cap: 'Accuracy and macro F1 across the production model, two fusion variants, and five-fold cross-validation, all on an image-level held-out split.',
    alt: 'Grouped bar chart comparing accuracy and macro F1 for EfficientNet-B2 (cleaned), two fusion configurations, and five-fold cross-validation.',
  },
  {
    src: '/img/fig-confusion-matrix.png',
    title: 'Where it is right, and where it is not',
    cap: 'The full confusion matrix on the held-out test split, in counts and as per-class recall. Every headline figure traces back to this one table.',
    alt: 'Two confusion matrices for the held-out test split of 800 cases: raw counts on the left, row-normalised recall on the right.',
  },
  {
    src: '/img/fig-tumor-size.png',
    title: 'Accuracy against lesion size',
    cap: 'How performance changes as the lesion gets smaller — the honest boundary of what the model can currently resolve.',
    alt: 'Chart of classification accuracy grouped by lesion size.',
  },
  {
    src: '/img/fig-lever-result.png',
    title: 'A negative result, reported',
    cap: 'Loss shaping and schedule annealing were tried and did not improve the model. It is published here rather than dropped.',
    alt: 'Comparison of production and experimental configurations showing that the experimental changes slightly reduced accuracy, macro F1 and macro AUC and left glioma recall unchanged.',
  },
];

/* ---------------------------------------------- application walkthrough --
   Feature names come from the brief; each maps to a real module in the
   repository. `screen` is the filename to drop into public/screens/.
   -------------------------------------------------------------------- */
const STEPS = [
  { t: 'MRI upload', d: 'A single brain MRI slice enters the workflow.', screen: '01-upload.png' },
  { t: 'Classification', d: 'Four categories: glioma, meningioma, pituitary, no tumour.', screen: '02-classification.png' },
  { t: 'Probabilities', d: 'Per-class confidence shown alongside the prediction.', screen: '03-probabilities.png' },
  { t: 'Independent segmentation', d: 'A lesion boundary produced without the classifier’s attention.', screen: '04-segmentation.png' },
  { t: 'Grad-CAM', d: 'Visual evidence for the classification decision — view only.', screen: '05-gradcam.png' },
  { t: 'Clinician verification', d: 'The clinician confirms or rejects what the system proposed.', screen: '06-verification.png' },
  { t: 'Brush correction', d: 'The clinician redraws the boundary directly on the slice.', screen: '07-brush.png' },
  { t: 'Automated report', d: 'A structured report and PDF export from the verified case.', screen: '08-report.png' },
];

/* ---------------------------------------------------------------- demos --
   Stable slots. The files below can be added or replaced at any time without
   touching the layout: drop the .mp4 (and optionally a .jpg poster frame) into
   public/demos/ under these exact names, rebuild, redeploy. Nothing else
   changes — not the section, not the page, not the production URL, not the QR.
   -------------------------------------------------------------------- */
const DEMOS = [
  {
    n: 'Demo 01',
    t: 'Successful AI Analysis',
    d: 'A real AdaptiveScan workflow demonstrating brain MRI analysis, classification, and successful lesion segmentation.',
    src: '/demos/demo-success.mp4',
    poster: '/demos/demo-success.jpg',
    accent: '#3FA9B8',
    stage: 'Pathway A + Pathway B, no correction needed',
  },
  {
    n: 'Demo 02',
    t: 'Clinician-Guided Refinement',
    d: 'A real AdaptiveScan case where the initial segmentation requires refinement, the clinician corrects the tumor boundary, and the verified feedback is preserved by the system.',
    src: '/demos/demo-clinician-refinement.mp4',
    poster: '/demos/demo-clinician-refinement.jpg',
    accent: '#5FBF92',
    stage: 'Clinician verification and brush correction',
  },
];

/* --------------------------------------------------------------- QR hub -- */
const QRS = [
  { code: '/qr/qr-app.svg', t: 'Live app', d: 'Open the deployed AdaptiveScan workspace in a browser.', cta: 'Launch', href: LINKS.app, ext: true },
  { code: '/qr/qr-github.svg', t: 'GitHub repository', d: 'Source code, architecture, and experiments.', cta: 'View code', href: LINKS.github, ext: true },
  { code: '/qr/qr-paper.svg', t: 'Research paper', d: 'The full ActiveClinician manuscript as a PDF.', cta: 'Read paper', href: LINKS.paper, ext: true },
  { code: '/qr/qr-demos.svg', t: 'Demo videos', d: 'The two recorded walkthroughs on this page.', cta: 'Watch', href: LINKS.demos, ext: false },
];

/* =========================================================================
   Render
   ========================================================================= */
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const initials = (name) => name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase();

const ARROW = '<svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M5 2h7v7M12 2 4 10M9 12H2V5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
// Document glyph for CV links — same weight and box as ARROW, so a "View CV"
// card sits at exactly the same visual level as a "View portfolio" one.
const DOC = '<svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M3.2 1.6h5L11 4.4v8H3.2z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M7.9 1.7v2.9h2.9M5.2 7.4h3.6M5.2 9.6h2.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/* --- team --- */
const teamGrid = $('#team-grid');
if (teamGrid) {
  teamGrid.innerHTML = TEAM.map((m) => {
    const media = m.photo
      ? `<img src="${m.photo}" alt="Portrait of ${esc(m.name)}" width="640" height="800" loading="lazy" decoding="async">`
      : `<div class="member__mono" role="img" aria-label="${esc(m.name)} — photograph not yet supplied"><span>${initials(m.name)}</span></div>`;

    // One destination per member. Portfolio first, then CV. Never a dead button.
    let btn = '';
    if (m.portfolio) {
      btn = `<a class="btn btn--ghost btn--sm" href="${m.portfolio}" target="_blank" rel="noopener"
                aria-label="View ${esc(m.name)}'s portfolio (opens in a new tab)">View portfolio ${ARROW}</a>`;
    } else if (m.cv) {
      btn = `<a class="btn btn--ghost btn--sm" href="${m.cv}" target="_blank" rel="noopener"
                aria-label="View ${esc(m.name)}'s CV as a PDF (opens in a new tab)">View CV ${DOC}</a>`;
    }

    return `<li class="member">
      <div class="member__photo">${media}</div>
      <div class="member__body">
        <p class="member__name">${esc(m.name)}</p>
        <p class="member__role">${esc(m.role)}</p>
        ${btn}
      </div>
    </li>`;
  }).join('');
}

/* --- gallery --- */
const galleryEl = $('#gallery');
if (galleryEl) {
  galleryEl.innerHTML = GALLERY.map((g, i) => `
    <button class="shot" type="button" data-i="${i}" aria-label="Enlarge: ${esc(g.title)}">
      <span class="shot__media">
        <img src="${g.src}" alt="${esc(g.alt)}" loading="lazy" decoding="async">
        <span class="shot__zoom" aria-hidden="true">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="6" cy="6" r="4.4" stroke="currentColor" stroke-width="1.5"/><path d="M9.4 9.4 13 13M6 4.1v3.8M4.1 6h3.8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
        </span>
      </span>
      <span class="shot__body">
        <span class="shot__t">${esc(g.title)}</span>
        <span class="shot__c">${esc(g.cap)}</span>
      </span>
    </button>`).join('');
}

/* --- application steps --- */
const chipsEl = $('#chips');
if (chipsEl) {
  chipsEl.innerHTML = STEPS.map((s) => `<div class="chip"><b>${esc(s.t)}</b><span>${esc(s.d)}</span></div>`).join('');
}

/* --- demos ---
   A video element is only emitted when a file is actually present, so the
   page never ships a broken player. Presence is probed once at runtime. */
const demosGrid = $('#demos-grid');

/**
 * A designed poster plate for a demo slot whose recording has not been added
 * yet. It carries the section's own two-rail motif in the demo's accent
 * colour, so the card reads as a finished, intentional frame rather than as a
 * broken or empty player. It never implies a frame of the actual recording.
 */
function posterPlate(d) {
  return `<svg class="demo__plate" viewBox="0 0 640 360" role="img" aria-label="${esc(d.t)} — recording slot, not yet added">
    <rect width="640" height="360" fill="#0A1A2C"/>
    <g stroke="${d.accent}" fill="none" opacity="0.34">
      <path d="M96 150h180" stroke-width="2" stroke-linecap="round"/>
      <path d="M364 150h180" stroke-width="2" stroke-linecap="round"/>
      <path d="M96 210h180" stroke-width="2" stroke-linecap="round" stroke-dasharray="5 7"/>
      <path d="M364 210h180" stroke-width="2" stroke-linecap="round" stroke-dasharray="5 7"/>
    </g>
    <g opacity="0.5" stroke="${d.accent}" fill="none" stroke-width="1.2">
      <path d="M40 40h26M40 40v26M600 40h-26M600 40v26M40 320h26M40 320v-26M600 320h-26M600 320v-26"/>
    </g>
    <circle cx="320" cy="180" r="34" fill="none" stroke="${d.accent}" stroke-width="2" opacity="0.9"/>
    <path d="M310 165v30l26-15z" fill="${d.accent}" opacity="0.9"/>
    <text x="320" y="258" text-anchor="middle" fill="#B7CBDA"
          font-family="IBM Plex Sans, system-ui, sans-serif" font-size="17" font-weight="600">${esc(d.t)}</text>
    <text x="320" y="284" text-anchor="middle" fill="#6E8CA5"
          font-family="IBM Plex Mono, monospace" font-size="12" letter-spacing="1.6">${esc(d.stage.toUpperCase())}</text>
  </svg>`;
}

function demoCard(d, hasVideo) {
  const frame = hasVideo
    ? `<video controls preload="metadata" playsinline width="640" height="360">
         <source src="${d.src}" type="video/mp4">
         Your browser cannot play this video. <a href="${d.src}">Download the recording</a>.
       </video>`
    : posterPlate(d);

  const status = hasVideo
    ? ''
    : `<p class="demo__slot"><span class="demo__dot" aria-hidden="true"></span>Recording slot —
        <code>${esc(d.src.replace('/demos/', ''))}</code> in <code>public/demos/</code></p>`;

  return `<article class="demo">
    <p class="demo__n">${esc(d.n)}</p>
    <div class="demo__frame">${frame}</div>
    <div class="demo__body">
      <h3>${esc(d.t)}</h3>
      <p>${esc(d.d)}</p>
      ${status}
    </div>
  </article>`;
}

async function exists(url) {
  // The single-file artifact bundle sets this: the recordings cannot exist
  // there, so probing for them would only log a network error.
  if (window.__ADAPTIVESCAN_NO_VIDEO_PROBE__) return false;
  try {
    const r = await fetch(url, { method: 'HEAD' });
    return r.ok && !(r.headers.get('content-type') || '').includes('text/html');
  } catch {
    return false;
  }
}

if (demosGrid) {
  // Render the honest fallback first, then upgrade if the files are there.
  demosGrid.innerHTML = DEMOS.map((d) => demoCard(d, false)).join('');
  Promise.all(DEMOS.map((d) => exists(d.src))).then((present) => {
    if (present.some(Boolean)) {
      demosGrid.innerHTML = DEMOS.map((d, i) => demoCard(d, present[i])).join('');
    }
  });
}

/* --- QR hub --- */
const qrHub = $('#qr-hub');
if (qrHub) {
  qrHub.innerHTML = QRS.map((q) => `
    <article class="qrc">
      <span class="qrc__code"><img src="${q.code}" alt="QR code for ${esc(q.t)}" loading="lazy" decoding="async"></span>
      <h3>${esc(q.t)}</h3>
      <p>${esc(q.d)}</p>
      <a class="btn btn--ghost btn--sm" href="${q.href}"${q.ext ? ' target="_blank" rel="noopener"' : ''}>${esc(q.cta)}${q.ext ? ' ' + ARROW : ''}</a>
    </article>`).join('');
}

/* =========================================================================
   Interactions
   ========================================================================= */

/* --- header: stuck state + mobile menu --- */
const hdr = $('#hdr');
const burger = $('#burger');
const nav = $('#nav');

const onScroll = () => hdr && hdr.setAttribute('data-stuck', String(window.scrollY > 8));
onScroll();
window.addEventListener('scroll', onScroll, { passive: true });

if (burger && hdr && nav) {
  const setOpen = (open) => {
    hdr.setAttribute('data-open', String(open));
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  };
  burger.addEventListener('click', () => setOpen(hdr.getAttribute('data-open') !== 'true'));
  nav.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setOpen(false); });
  const mq = window.matchMedia('(min-width: 941px)');
  mq.addEventListener('change', () => setOpen(false));
}

/* --- scroll reveal + spine draw-on --- */
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const reveals = document.querySelectorAll('.rv');

if (reduce || !('IntersectionObserver' in window)) {
  reveals.forEach((el) => el.classList.add('is-in'));
  $('#spine')?.classList.add('is-in');
} else {
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
  reveals.forEach((el) => io.observe(el));

  const spine = $('#spine');
  if (spine) {
    const so = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('is-in'); so.unobserve(en.target); } });
    }, { threshold: 0.22 });
    so.observe(spine);
  }
}

/* --- nav current-section highlight --- */
const navLinks = [...document.querySelectorAll('.nav__list a')];
const sections = navLinks
  .map((a) => document.querySelector(a.getAttribute('href')))
  .filter(Boolean);

if (sections.length && 'IntersectionObserver' in window) {
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      const link = navLinks.find((a) => a.getAttribute('href') === `#${en.target.id}`);
      if (link && en.isIntersecting) {
        navLinks.forEach((a) => a.removeAttribute('aria-current'));
        link.setAttribute('aria-current', 'true');
      }
    });
  }, { rootMargin: '-45% 0px -50% 0px' });
  sections.forEach((s) => spy.observe(s));
}

/* --- lightbox --- */
const lb = $('#lb');
const lbImg = $('#lb-img');
const lbTitle = $('#lb-title');
const lbCap = $('#lb-cap');
let lbIndex = 0;
let lastFocus = null;

function showAt(i) {
  lbIndex = (i + GALLERY.length) % GALLERY.length;
  const g = GALLERY[lbIndex];
  lbImg.src = g.src;
  lbImg.alt = g.alt;
  lbTitle.textContent = g.title;
  lbCap.textContent = g.cap;
}

function openLb(i) {
  lastFocus = document.activeElement;
  showAt(i);
  lb.hidden = false;
  lb.setAttribute('open', '');
  document.body.style.overflow = 'hidden';
  $('#lb-close').focus();
}

function closeLb() {
  lb.hidden = true;
  lb.removeAttribute('open');
  document.body.style.overflow = '';
  if (lastFocus) lastFocus.focus();
}

if (lb && galleryEl) {
  galleryEl.addEventListener('click', (e) => {
    const btn = e.target.closest('.shot');
    if (btn) openLb(Number(btn.dataset.i));
  });

  $('#lb-close').addEventListener('click', closeLb);
  $('#lb-prev').addEventListener('click', () => showAt(lbIndex - 1));
  $('#lb-next').addEventListener('click', () => showAt(lbIndex + 1));
  lb.addEventListener('click', (e) => { if (e.target === lb) closeLb(); });

  document.addEventListener('keydown', (e) => {
    if (lb.hidden) return;
    if (e.key === 'Escape') closeLb();
    if (e.key === 'ArrowRight') showAt(lbIndex + 1);
    if (e.key === 'ArrowLeft') showAt(lbIndex - 1);
    if (e.key === 'Tab') {
      // keep focus inside the dialog
      const f = [...lb.querySelectorAll('button')].filter((el) => el.offsetParent !== null);
      if (!f.length) return;
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
}

/* --- pause any other video when one starts --- */
document.addEventListener('play', (e) => {
  if (e.target.tagName !== 'VIDEO') return;
  document.querySelectorAll('video').forEach((v) => { if (v !== e.target) v.pause(); });
}, true);
