# AdaptiveScan — Showcase Brand System

The internal design system for the AdaptiveScan showcase website. Every value here
exists as a CSS custom property in `src/styles.css`; change it there and the whole
site follows.

---

## 1. Where the identity comes from

The system is derived from three things that already existed in the project, not
invented for the website:

| Source | What it contributed |
| --- | --- |
| The supplied AdaptiveScan logo | The mark itself, and the cyan-to-navy relationship at its core |
| The project's own paper and thesis figures | Navy `#14314F` and teal `#157F8C` are the exact colours those figures were plotted in — the site and the research read as one artefact |
| The workflow the product implements | The two-pathway split, and the deliberate gap between the pathways, became the page's structural motif |

The logo is a glow mark drawn on black. It reads correctly only on a dark ground,
so it is always presented **inside a deep-navy tile** (header, footer) or on a
**navy band** (closing section) — never floated on white. The supplied wordmark
half of the lockup is very low contrast on navy and is therefore replaced with
live type; the mark is the identity carrier.

---

## 2. Colour

### Core

| Token | Hex | Role |
| --- | --- | --- |
| `--ink` | `#0B2038` | Deep navy. Headings, dark bands, logo tiles, QR modules |
| `--ink-2` | `#14314F` | Raised navy. Panel layering, primary-button hover |
| `--slate` | `#47606F` | Body copy — 6.6:1 on white |
| `--mute` | `#5A7385` | Captions, meta, disabled — 4.97:1 on white |
| `--paper` | `#FFFFFF` | Page ground |

### Accent

| Token | Hex | Role | Rule |
| --- | --- | --- | --- |
| `--teal` | `#157F8C` | Primary accent, Pathway B, CTAs | The only colour allowed to compete with navy |
| `--teal-deep` | `#0D5E6A` | Accent text on light, links, pressed | Use whenever teal carries type |
| `--verified` | `#2E7D5B` | Clinician verification and confirmed states | **Only** for clinician-in-the-loop meaning |
| `--amber` | `#B0722A` | Evidence, Grad-CAM, "pending" notices | **Only** where the project's own figures use amber |

### Surface

| Token | Hex | Role |
| --- | --- | --- |
| `--mist` | `#EEF2F5` | Alternating section fill |
| `--mist-2` | `#F7F9FB` | Card fill on white, plate chrome |
| `--line` | `#DCE4EA` | Hairline border |
| `--line-soft` | `#E9EEF2` | Internal divider |
| `--teal-wash` | `#E6F1F2` | Accent tint (eyebrow, institution tag) |
| `--verified-wash` | `#E7F1EC` | Verified tint (patient tag, clinician node) |
| `--amber-wash` | `#F7EFE3` | Notice fill |

### Rules

- **Navy carries authority, teal carries action, green carries the clinician.**
  Green never appears decoratively — if something is green, a human verified it.
- Amber is capped at one element per screenful.
- No gradients except two: the hero's near-invisible ground wash, and the logo
  tile. Nothing else gradients.
- Every text/background pair meets **WCAG AA** (4.5:1 body, 3:1 large). Verified
  programmatically in `scripts/qa.mjs`.

---

## 3. Typography

Three faces, self-hosted from `@fontsource` — no third-party font request, so the
page renders correctly on filtered conference wi-fi.

| Role | Face | Weights | Used for |
| --- | --- | --- | --- |
| Display | **Source Serif 4 Variable** | 600 | All headings, member names, figure titles, big numbers |
| Body / UI | **IBM Plex Sans** | 400 / 500 / 600 | Body copy, buttons, navigation, lists |
| Data / labels | **IBM Plex Mono** | 400 / 500 | Section eyebrows, stage numbers, metric labels, URLs, diagram labels |

**Why this pairing.** A serif display with an engineering-documentation sans is
what medical and scientific publishing actually looks like; it reads as
institutional rather than as a startup landing page. The mono face does real work
— it marks anything that is a *field value* (a URL, a measurement, a stage number)
rather than prose, which is the clinical-form logic the whole page is built on.

### Scale

All sizes are fluid `clamp()` values so nothing is ever merely shrunk.

| Token | Range | Use |
| --- | --- | --- |
| `--t-hero` | 44 → 96px | The single `<h1>` |
| `--t-h2` | 30 → 50px | Section titles |
| `--t-h3` | 19 → 24px | Card titles |
| `--t-lead` | 17 → 21px | Section intros, hero paragraphs |
| `--t-body` | 16.5px | Body copy |
| `--t-small` | 14.5px | Captions, meta |
| `--t-label` | 11px | Mono eyebrows — always uppercase, `0.16–0.22em` tracking |

Headings: line-height `1.12`, letter-spacing `-0.018em`, `text-wrap: balance`.
Body: line-height `1.65`, measure capped at `62ch`.

---

## 4. Spacing

4px base. `--s1 … --s10` = 4, 8, 12, 16, 24, 32, 48, 64, 96, 128px.

| Token | Value | Use |
| --- | --- | --- |
| `--section-y` | 72 → 140px | Vertical rhythm between bands |
| `--gutter` | 20 → 48px | Page side padding |
| `--max` | 1240px | Content column |
| `--measure` | 62ch | Maximum prose width |

Generous whitespace is the point. When in doubt, take space away from decoration,
not from the gaps between sections.

---

## 5. Shape

Radii are **deliberately non-uniform** — one radius everywhere is the single
clearest tell of a templated page.

| Token | Value | Applies to |
| --- | --- | --- |
| `--r-tile` | 3px | Labels, chips, QR frames, URL pills |
| `--r-btn` | 7px | Buttons, notices, inputs |
| `--r-media` | 12px | Images, video frames, lightbox |
| `--r-card` | 16px | Content cards, plates, panels |

Borders are always **1px `--line`**, except accent-bearing panels which use 1.5px.

---

## 6. Elevation

| Token | Use |
| --- | --- |
| `--lift-1` | Resting cards on a tinted band |
| `--lift-2` | Hover state, open mobile menu |
| `--lift-3` | The hero specimen plate only |

Cards on white use a border, not a shadow. Cards on `--mist` use both.

---

## 7. Buttons

| Variant | Fill | Use |
| --- | --- | --- |
| `.btn--primary` | Navy | The single most important action in a block |
| `.btn--accent` | Teal | Launch the live app |
| `.btn--ghost` | White + hairline | Secondary actions |
| `.btn--onink` | Translucent white | Any button on a navy band |
| `[aria-disabled="true"]` | Mist + mute | Awaiting a real URL — never a dead link |

- Minimum height **50px**; `.btn--sm` is 44px, and 48px below 640px.
- Every external button carries the outbound-arrow glyph. Internal ones never do.
- Label = the thing that happens. "Launch app" opens the app; "Read paper" opens
  the paper.

---

## 8. Section heads

Every section opens the same way — a clinical form field-label:

```
● SECTION LABEL          ← IBM Plex Mono, 11px, uppercase, teal, on a 1.5px rule
─────────────────
Section title            ← Source Serif 4, --t-h2
Optional lead paragraph  ← --t-lead, --slate, max 62ch
```

The mono label is not decoration: it names the section the way a field names its
value, which is the same logic a requisition form uses.

---

## 9. Image treatment

| Kind | Treatment |
| --- | --- |
| MRI slices | Black ground, `--r-card` frame, teal registration ticks at the corners, always with a caption stating the source corpus |
| Project figures | White ground, `contain` fit with 11px padding, never cropped — a figure that is cropped is a figure that is misquoted |
| Team photos | 4:5 portrait, `cover`, focal point at 24% from the top |
| Missing photos | Typographic monogram tile with a fine vertical rule pattern. **Never an AI-generated portrait** |
| Logo mark | Deep-navy tile, 9px radius, inset white hairline |

---

## 10. QR card treatment

Every QR on the site follows one pattern:

- Navy `#0B2038` modules on pure white — never tinted, never on a photo.
- 4-module quiet zone baked into the SVG; 9px of white padding on top of that.
- Framed in a 1px `--line` box at `--r-tile`.
- Minimum rendered size **92px**; hub cards render at up to 178px.
- Always accompanied by a **visible title, a one-line description, and a tappable
  button** — a QR is never the only route to the destination.
- Error-correction level **Q** (25%), so a code still scans from a projected slide
  or a printed handout with a scuff on it.

---

## 11. Motion

- Scroll reveal: 16px rise + fade, 0.7s, one-shot, unobserved after firing.
- The workflow diagram draws its connectors on, then pops its nodes in sequence.
  This is the page's one orchestrated moment; nothing else animates on scroll.
- Hover: 3–4px lift on cards, colour transitions at 0.18s.
- `prefers-reduced-motion: reduce` disables all of it and shows every final state.

---

## 12. The signature

The page has exactly one memorable element: **the two-pathway spine** in
*From an MRI scan to a connected clinical workflow*.

It is memorable because it is true. AdaptiveScan's actual contribution is that
classification and localization never touch, so the diagram renders the *absence*
of a connection — a dotted amber gap labelled "no shared path" — as its focal
point. The negative space is the product.

Everything around it is kept quiet so it can carry the page.
