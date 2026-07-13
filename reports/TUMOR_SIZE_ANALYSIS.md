# Tumor-Size & Morphometry Analysis

Two parts: (A) the **geometric/morphometric methodology** implemented in
`braintumor.tumor_analysis`, and (B) an empirical study of how classification
**accuracy depends on tumor size** on the held-out test set.

---

## Part A — Morphometric methodology (`tumor_analysis.py`)

Given a binary tumor mask (from the XAI-guided segmenter) and a brain mask, the
analyzer computes the following, all as pure functions over the mask:

### A.1 Area & basic geometry — `geometric_features()`
- **Area** = foreground pixel count; **area % of brain** = `100 · area / brain_area`
  (brain area, not whole image, is the denominator — the image is mostly black).
- **Perimeter** = contour arc length; **equivalent diameter** = `sqrt(4·area/π)`.
- **Circularity** = `4π·area / perimeter²` (1.0 = perfect circle).
- **Solidity** = `area / convex_hull_area` (1.0 = convex; lower = lobulated).
- **Compactness**, **aspect ratio**, axis-aligned **bounding box**.

### A.2 Axes, orientation & volume — `morphometric_features()`
An ellipse is fitted to the largest contour (`cv2.fitEllipse`) to obtain:
- **Major / minor axis** lengths (px) and the in-plane **orientation angle** (deg),
- **Elongation** = `minor / major` (1.0 ≈ round, →0 = elongated),
- **Ellipsoidal volume estimate**:

  $$ V = \tfrac{4}{3}\,\pi\,a\,b\,c $$

  where `a = major/2` and `b = minor/2` are the in-plane semi-axes. The
  out-of-plane semi-axis `c` is **unobservable from a single 2-D slice**, so a
  prolate-spheroid assumption `c = b` is used.

  > **Honesty caveat (carried in the JSON as `volume_caveat`):** this is an
  > order-of-magnitude *single-slice* estimate, **not** a validated 3-D tumor
  > volume. A real volume requires summing segmented areas across the full MRI
  > stack (`V ≈ Σ areaᵢ · slice_thickness`). If a pixel spacing (mm/px) is
  > supplied, the function also returns mm and mm³ values.

### A.3 Location — `location_analysis()` + `quadrant_localization()`
- **Hemisphere:** the tumor centroid is compared to the brain **mid-line**
  (brain-mask centroid x), giving image-left / image-right / central.
- **Quadrant mapping:** the brain bounding box's horizontal and vertical
  mid-lines split the brain into four quadrants; the centroid maps to one of
  **{superior, inferior} × {image-left, image-right}**.
- Both flag the **radiological convention** (image-left = patient-right) so the
  side is never silently mis-attributed to patient anatomy.

### A.4 Shape & intensity — `shape_analysis()`, `intensity_analysis()`
- Rule-based shape class (`regular` / `irregular` / `highly_irregular`) from
  solidity + circularity, with the reasoning string attached.
- Intensity mean/std/min/max inside the mask (0–255 grayscale).

All of the above serialize into `TumorReport.to_dict()` / `to_llm_payload()` and
into the case `result.json`, so the LLM and the report get the exact numbers.

> Every morphometric number is only as good as the input mask. The current mask is
> an XAI-guided *weak* segmentation (no BraTS ground truth), so treat absolute
> values as approximate; the relative descriptors (elongation, quadrant, shape)
> are robust.

---

## Part B — How classification accuracy depends on tumor size

This part stratifies the **held-out test set** by estimated lesion size and measures
per-bucket accuracy for the production model (`effnet_b2_4c_clean`,
EfficientNetB2 @ 260px).

## 1. Methodology (and its honest limits)

- **Size estimate.** The dataset has no ground-truth tumor masks (no BraTS-style
  annotations), so size is estimated from the model's own **XAI-guided weak
  segmentation** (`braintumor.segmentation`): Grad-CAM++ attention → GrabCut
  refinement → mask, expressed as **% of estimated brain area**.
- **Size buckets** (% of brain area): `very_small <5%`, `small 5–15%`,
  `medium 15–30%`, `large ≥30%`.
- **Caveat.** Because the size label is *model-derived*, this is an analysis of
  behavior vs *apparent attended size*, not vs a radiologist-measured diameter.
  It is directionally valid and reproducible, and the exact script ships with the
  project, but the absolute bucket boundaries are descriptive, not clinical.
- **Sample:** 150 tumor test images (50 each glioma / meningioma / pituitary).

## 2. Results — accuracy by tumor size

| Size bucket | N | Accuracy |
|---|---:|---:|
| very_small (<5% brain) | 29 | **86.2%** |
| small (5–15%) | 65 | 92.3% |
| medium (15–30%) | 36 | **100.0%** |
| large (≥30%) | 20 | 90.0% |
| **All** | 150 | 92.7% |

### Ranking (easiest → hardest for the model)
1. **medium** tumors — 100% (clearest, best-resolved signal)
2. **small** — 92.3%
3. **large** — 90.0%
4. **very_small** — 86.2% (hardest)

## 3. Why accuracy drops for very small tumors

1. **Resolution / receptive field.** A lesion under ~5% of brain area maps to only a
   handful of cells on the backbone's final 9×9 (B2) feature grid. Fine texture cues
   that separate glioma from meningioma are sub-pixel at that scale and get averaged
   away by global pooling.
2. **Context dilution.** With a tiny lesion, most of the input is healthy tissue, so
   the global-average-pooled feature vector is dominated by background.
3. **Down-sampling loss.** Resizing a 512² slice to 260² compounds the loss of small
   high-frequency detail.

The dip at the **large** bucket is a different effect: the largest lesions are
disproportionately gliomas, which sit on the noisy glioma↔meningioma boundary, and
very large bright regions also stress the weak-segmentation size estimate.

## 4. Why higher-resolution / multi-scale models help small tumors

- **Input resolution directly sets the smallest resolvable lesion.** EfficientNet**B2
  @260** already beats the **B0 @224** baseline on the hard classes partly for this
  reason; **B3 @300** is expected to extend the gain specifically in the
  `very_small`/`small` buckets (more cells cover a small lesion → less averaging).
- **Dual-backbone fusion** adds a complementary feature scale (Xception's
  depthwise-separable filters), which empirically stabilizes borderline small cases.
- **TTA** (small shifts/zoom) helps small lesions most, because a few-pixel shift
  changes which feature-grid cell the lesion lands on.

## 5. Recommendations for small-tumor performance
1. Train/evaluate **EfficientNetB3 @300** and compare the `very_small` bucket head-to-head.
2. Add **multi-crop TTA** focused on the attended region for low-confidence small cases.
3. Once a real segmenter exists, replace the model-derived size with a measured
   diameter to validate these buckets.

*Reproduce this table:* the stratification loop uses `braintumor.pipeline` +
`braintumor.segmentation` and runs in a few minutes on CPU.
