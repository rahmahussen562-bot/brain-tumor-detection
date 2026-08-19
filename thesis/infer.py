"""Resumable chunked inference over the exact seeded 800-image test split.

Reproduces braintumor.data.build_dataframes (seed 42, stratified 50/50 of
Testing/) and the eval generator path (raw [0,255], nearest resize, 260px).
Writes one .npy per chunk to /tmp/evalout/chunks so the run survives the
sandbox's per-call time limit; re-run until it prints ALL DONE.
"""
import os
import sys
import time

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path("/sessions/loving-fervent-bohr/mnt/Gradeproject")
TEST_DIR = ROOT / "Datasets" / "archive (2)" / "Testing"
MODEL_PATH = ROOT / "models" / "effnet_b2_4c_clean.keras"
OUT = Path("/tmp/evalout")
CH = OUT / "chunks"
CH.mkdir(parents=True, exist_ok=True)

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
SEED, IMG_SIZE, CHUNK = 42, 260, 100
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
BUDGET = 32.0  # seconds of work per invocation


def build_split():
    rows = []
    for d in sorted(TEST_DIR.iterdir()):
        if d.is_dir() and d.name in set(CLASSES):
            for img in sorted(d.iterdir()):
                if img.suffix.lower() in IMG_EXTS:
                    rows.append({"Class Path": str(img), "Class": d.name})
    pool = pd.DataFrame(rows)
    _, test_df = train_test_split(
        pool, train_size=0.5, random_state=SEED, stratify=pool["Class"]
    )
    return test_df.reset_index(drop=True)


def main():
    t0 = time.time()
    test_df = build_split()
    n = len(test_df)
    test_df.to_csv(OUT / "test_split.csv", index=False)

    todo = [s for s in range(0, n, CHUNK)
            if not (CH / f"p_{s:04d}.npy").exists()]
    if not todo:
        print(f"ALL DONE ({n} images)")
        return

    import tensorflow as tf
    _DROP = ("renorm", "renorm_clipping", "renorm_momentum",
             "quantization_config")
    _L = tf.keras.layers.Layer
    _orig = _L.__init__

    def _patched(self, *a, **kw):
        for k in _DROP:
            kw.pop(k, None)
        _orig(self, *a, **kw)

    _L.__init__ = _patched
    from tensorflow.keras.utils import load_img, img_to_array

    model = tf.keras.models.load_model(MODEL_PATH, compile=False)
    print(f"[model] loaded ({time.time()-t0:.1f}s), {len(todo)} chunks left")

    for s in todo:
        if time.time() - t0 > BUDGET:
            print("[budget] pausing; re-run to continue")
            break
        e = min(s + CHUNK, n)
        paths = test_df["Class Path"].iloc[s:e].tolist()
        X = np.zeros((len(paths), IMG_SIZE, IMG_SIZE, 3), dtype=np.float32)
        for i, p in enumerate(paths):
            X[i] = img_to_array(load_img(
                p, color_mode="rgb", target_size=(IMG_SIZE, IMG_SIZE),
                interpolation="nearest"))
        probs = model.predict(X, batch_size=16, verbose=0)
        np.save(CH / f"p_{s:04d}.npy", probs.astype(np.float32))
        print(f"  chunk {s:4d}-{e:4d} done  ({time.time()-t0:.1f}s)")

    left = [s for s in range(0, n, CHUNK)
            if not (CH / f"p_{s:04d}.npy").exists()]
    print("ALL DONE" if not left else f"{len(left)} chunks remaining")


if __name__ == "__main__":
    main()
