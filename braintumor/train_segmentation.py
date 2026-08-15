"""braintumor/train_segmentation.py - Attention U-Net training entry point.

    py -m braintumor.train_segmentation                 # experimental -> _exp file
    py -m braintumor.train_segmentation --epochs 30
    py -m braintumor.train_segmentation --production    # promote to attention_unet.keras

Trains/refreshes the standalone Attention U-Net (Tier-2 of the segmentation
cascade) on the accumulated CLINICIAN-VERIFIED masks in the feedback cache, using
the hybrid Dice+Focal loss and cosine schedule when the experimental flag is set.

HONEST LIMITS (read before quoting any number)
----------------------------------------------
* This dataset provides NO pixel-level ground-truth masks. The only supervised
  signal is the clinician brush corrections accumulated through the human-in-the-
  loop workflow.
* With a small number of such masks and NO held-out ground-truth TEST set, the
  reported validation Dice/IoU is high-variance and is NOT a publishable
  benchmark. For a real Dice/IoU benchmark, supply an external labeled dataset
  (e.g. BraTS) with a proper train/val/test split and call
  ``braintumor.segmentation.train_attention_unet`` on it directly.
* Experimental runs save to ``models/attention_unet_exp.keras`` and do NOT
  overwrite the production ``attention_unet.keras`` the registry auto-promotes.
"""
from __future__ import annotations
import os
import argparse
from pathlib import Path
from . import config
from  .segmentation import train_attention_unet

DATASET_DIR = Path(r"D:\Gradeproject\Datasets\archive (2)")
def main() -> None:
    ap = argparse.ArgumentParser(description="Train Attention U-Net on Large External Dataset.")
    ap.add_argument("--epochs", type=int, default=getattr(config, "SEG_EPOCHS", 30))
    ap.add_argument("--dataset-path", type=str, default=str(DATASET_DIR),
                    help="Path to the large dataset directory")
    ap.add_argument("--production", action="store_true",
                    help="Save directly to attention_unet.keras (production model)")
    args = ap.parse_args()

    target_path = Path(args.dataset_path)

    print("=" * 74)
    print(" Attention U-Net Training on External Dataset")
    print(f" Target Dataset Path: {target_path}")
    print("=" * 74)

    if not target_path.exists():
        print(f"[ERROR] Dataset path not found: {target_path}")
        print("Please verify the directory path exists on your system.")
        return

    experimental = not args.production
    
    try:
        out = train_attention_unet(
            dataset_dir=str(target_path),
            epochs=args.epochs,
            experimental=experimental
        )
        if out:
            print(f"[done] Model successfully trained and saved to -> {out}")
        else:
            print("[warning] Training finished but no output path was returned.")
    except Exception as e:
        print(f"[ERROR] Failed during training: {e}")
        print("\n TIP: Check if your dataset directory structure matches the expected input of 'train_attention_unet'.")


if __name__ == "__main__":
    main()
