# Exploratory Data Analysis - Brain Tumor MRI

Dataset: `archive (2)` | train images: **5600**, test images: **1600** | stats sampled at 150/class.

## 1. Class & healthy/tumor distribution
![class distribution](artifacts/eda/class_distribution.png)

| Class | Train | Test |
|---|---:|---:|
| glioma | 1400 | 400 |
| meningioma | 1400 | 400 |
| notumor | 1400 | 400 |
| pituitary | 1400 | 400 |

- **Healthy vs tumor (train):** 1400 healthy vs 4200 tumor.
- **Imbalance ratio (max/min class):** 1.0 -> the set is **perfectly balanced**. Class weighting is therefore a safeguard, not a necessity; the dominant residual error is *label noise* (SARTAJ glioma contamination), not imbalance.

## 2. Tumor-subtype distribution
![subtype](artifacts/eda/subtype_distribution.png)

Subtype counts (train): {'glioma': 1400, 'meningioma': 1400, 'pituitary': 1400}.

## 3. Image dimensions
![dimensions](artifacts/eda/dimensions.png)

- Unique sizes sampled: **80**; most common **512x512**.
- Width range [150, 1149], height range [168, 1075].
- **Implication:** images are not a single fixed size, so a deterministic resize (to 224/260/299 per backbone) is required and is handled by `braintumor.preprocessing`.

## 4. Pixel-intensity analysis
![intensity](artifacts/eda/intensity.png)

Per-class mean intensity (0-255): {'glioma': 35.0, 'meningioma': 40.6, 'notumor': 60.8, 'pituitary': 49.2}. Distributions overlap heavily across classes, confirming the task is texture/shape-driven, not a trivial brightness threshold.

## 5. Sample MRI visualization
![samples](artifacts/eda/sample_grid.png)

## 6. Data-quality checks
- Sampled **600** images; **0** failed to load.
- Colour modes present: {'L': 247, 'RGB': 353} (the loader forces RGB).
- Non-square images flagged: 22.

## 7. Augmentation strategy
![augmentation](artifacts/eda/augmentation.png)

Augmentations are **MRI-safe**: rotation, shift, zoom, brightness and *horizontal* flip only. Vertical flip is excluded (anatomically invalid for axial brain MRI). CLAHE+denoise is shown as an optional enhancement track.

## 8. Outlier analysis
![outliers](artifacts/eda/outliers.png)

- Intensity outliers flagged (|z|>2.5): **19**. These are candidates for manual review (over/under-exposed slices, non-brain images).

## Key takeaways
1. The 4-class set is essentially balanced - **do not chase accuracy via resampling**; target the glioma/meningioma label noise instead.
2. Variable image sizes -> deterministic per-backbone resize is mandatory.
3. Class intensity overlap -> the model must learn morphology; CLAHE may help only if applied at BOTH train and inference time.
4. A small number of intensity outliers exist and are worth a manual pass.
