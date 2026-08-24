#!/usr/bin/env python3
"""scripts/upload_weights.py - Upload the production 4-class weights to HF Hub.

Pushes ``models/effnet_b2_4c_clean.keras`` to a Hugging Face model repo so that
Streamlit Cloud (where the weights are too large for git) can download it on
first boot via braintumor.registry. Run this once locally after training, and
again whenever the weights change.

Exact command (from the repo root):

    # 1) create a token with WRITE access: https://huggingface.co/settings/tokens
    # 2) pass it on the CLI ...
    python scripts/upload_weights.py --repo rahmahussen/adaptivescan-models --token hf_xxx

    # ... or via environment variables instead of flags:
    #   bash/zsh : HF_TOKEN=hf_xxx ADAPTIVESCAN_HF_REPO=rahmahussen/adaptivescan-models python scripts/upload_weights.py
    #   PowerShell: $env:HF_TOKEN="hf_xxx"; $env:ADAPTIVESCAN_HF_REPO="rahmahussen/adaptivescan-models"; python scripts/upload_weights.py

Then set ADAPTIVESCAN_HF_REPO (and HF_TOKEN if the repo is private) in the
Streamlit Cloud app's Secrets so the deployed app can pull the file.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Repo root = parent of this scripts/ directory, so the script works regardless
# of the current working directory.
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "models" / "effnet_b2_4c_clean.keras"
DEFAULT_REPO = "rahmahussen/adaptivescan-models"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Upload local model weights to a Hugging Face Hub model repo.")
    ap.add_argument("--repo", default=os.getenv("ADAPTIVESCAN_HF_REPO", DEFAULT_REPO),
                    help="Target HF repo id, e.g. 'user/adaptivescan-models' "
                         "(env: ADAPTIVESCAN_HF_REPO).")
    ap.add_argument("--token", default=os.getenv("HF_TOKEN"),
                    help="HF token with WRITE access (env: HF_TOKEN).")
    ap.add_argument("--file", type=Path, default=DEFAULT_FILE,
                    help=f"Local weights file to upload (default: {DEFAULT_FILE}).")
    ap.add_argument("--private", action="store_true",
                    help="Create the repo as private (default: public).")
    args = ap.parse_args()

    local = Path(args.file).resolve()
    filename = local.name

    # --- pre-flight checks (fail early, fail clearly) ----------------------
    if not local.exists():
        raise SystemExit(
            f"[error] weights file not found: {local}\n"
            "        Train the model first (python -m braintumor.train_4class) "
            "or pass --file with the correct path.")
    if not args.token:
        raise SystemExit(
            "[error] no HF token. Pass --token hf_xxx or set the HF_TOKEN "
            "environment variable (needs WRITE access).")

    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit("[error] huggingface_hub is not installed. Run: "
                         "pip install huggingface_hub")

    size_mb = local.stat().st_size / 1e6
    print(f"[upload] file   : {local}  ({size_mb:.1f} MB)")
    print(f"[upload] repo   : {args.repo}  ({'private' if args.private else 'public'})")
    print(f"[upload] target : {filename} (repo root)")

    api = HfApi(token=args.token)

    # 1) ensure the repo exists (idempotent) --------------------------------
    print("[upload] ensuring the repo exists ...")
    api.create_repo(repo_id=args.repo, repo_type="model",
                    private=args.private, exist_ok=True)

    # 2) upload the file to the repo root -----------------------------------
    print("[upload] uploading (this can take a minute) ...")
    api.upload_file(
        path_or_fileobj=str(local),
        path_in_repo=filename,
        repo_id=args.repo,
        repo_type="model",
        commit_message=f"Upload {filename} ({size_mb:.1f} MB)",
    )

    url = f"https://huggingface.co/{args.repo}/blob/main/{filename}"
    print(f"[done] uploaded OK -> {url}")
    print("[next] set this in your Streamlit Cloud Secrets:")
    print(f'       ADAPTIVESCAN_HF_REPO = "{args.repo}"')
    if args.private:
        print('       HF_TOKEN = "hf_..."   # required because the repo is private')
    return 0


if __name__ == "__main__":
    sys.exit(main())
