import os
import glob
import warnings

# Suppress the noisy TensorFlow warning messages.
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
warnings.filterwarnings("ignore")

from braintumor.pipeline import BrainTumorPipeline

print("Loading the model... (this may take a few seconds)")
pipe = BrainTumorPipeline(verbose=False)
print("Starting the AdaptiveScan unified-system test across all classes:\n")

for cls in ["glioma", "meningioma", "pituitary", "notumor"]:
    # Make sure this dataset path matches the one on your machine.
    files = sorted(glob.glob(f"Datasets/archive (2)/Testing/{cls}/*.jpg"))
    if files:
        f = files[0]
        out = pipe.analyze(f, make_figures=False)
        r = out["result"]

        # Collect the results.
        xm = r.xai_summary.method if r.xai_summary else "None"
        seg = r.segmentation_summary
        segs = f"{seg.mask_brain_coverage_pct:.1f}% ({seg.method})" if seg else "None"

        # Print the result.
        print(f"Class: {cls:11s} -> Diagnosis: {r.prediction:11s} | "
              f"Confidence: {r.confidence:.3f} | XAI: {xm} | Segmentation: {segs}")
    else:
        print(f"No images found for class '{cls}' at the given path.")
