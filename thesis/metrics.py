"""Assemble chunked predictions into the full metric suite + figures."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, confusion_matrix,
                             classification_report, roc_curve, auc,
                             precision_recall_fscore_support)

OUT = Path("/tmp/evalout")
CH = OUT / "chunks"
CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
PRETTY = ["Glioma", "Meningioma", "No tumor", "Pituitary"]

test_df = pd.read_csv(OUT / "test_split.csv")
probs = np.concatenate([np.load(f) for f in sorted(CH.glob("p_*.npy"))], axis=0)
y_true = test_df["Class"].map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
y_pred = probs.argmax(axis=1)
assert len(y_true) == len(y_pred) == 800

acc = accuracy_score(y_true, y_pred)
prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
mauc = roc_auc_score(y_true, probs, multi_class="ovr", average="macro")

EXP = dict(accuracy=0.94875, precision=0.9510182466886689,
           recall=0.94875, f1=0.9475983707506982,
           roc_auc=0.9875958333333333)
print("=== REPRODUCTION CHECK vs effnet_b2_4c_clean_summary.json (test_plain) ===")
got = dict(accuracy=acc, precision=prec, recall=rec, f1=f1, roc_auc=mauc)
ok = True
for k, v in EXP.items():
    d = abs(got[k] - v)
    ok &= d < 5e-4
    print(f"  {k:10s} got {got[k]:.6f}  expected {v:.6f}  diff {d:.2e}")
print("  => EXACT MATCH" if ok else "  => MISMATCH")

cm = confusion_matrix(y_true, y_pred, labels=range(4))
print("\nConfusion matrix (rows=true, cols=pred):\n", cm)
print("\n" + classification_report(y_true, y_pred, target_names=CLASSES,
                                   digits=4, zero_division=0))

p_c, r_c, f_c, s_c = precision_recall_fscore_support(
    y_true, y_pred, labels=range(4), zero_division=0)

roc = {}
for i, c in enumerate(CLASSES):
    fpr, tpr, _ = roc_curve((y_true == i).astype(int), probs[:, i])
    roc[c] = dict(fpr=fpr.tolist(), tpr=tpr.tolist(), auc=float(auc(fpr, tpr)))
    print(f"AUC[{c:11s}] = {roc[c]['auc']:.4f}")

conf = probs.max(axis=1)
correct = (y_pred == y_true)
cov_curve = []
for cov in [1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7]:
    k = int(round(cov * len(conf)))
    idx = np.argsort(-conf)[:k]
    cov_curve.append(dict(coverage=cov, n=k,
                          accuracy=float(correct[idx].mean())))
    print(f"coverage {cov:.2f} (n={k:3d}) -> accuracy {correct[idx].mean():.4f}")

res = dict(
    n_test=int(len(y_true)), classes=CLASSES,
    overall=dict(accuracy=float(acc), macro_precision=float(prec),
                 macro_recall=float(rec), macro_f1=float(f1),
                 macro_roc_auc=float(mauc)),
    reproduction_check=dict(expected=EXP, obtained=got, exact_match=bool(ok)),
    confusion_matrix=cm.tolist(),
    per_class={c: dict(precision=float(p_c[i]), recall=float(r_c[i]),
                       f1=float(f_c[i]), support=int(s_c[i]),
                       roc_auc=roc[c]["auc"]) for i, c in enumerate(CLASSES)},
    risk_coverage=cov_curve,
    roc_curves=roc,
)
(OUT / "test_eval_b2.json").write_text(json.dumps(res, indent=2))
np.save(OUT / "probs.npy", probs)
np.save(OUT / "y_true.npy", y_true)
print(f"\n[saved] {OUT/'test_eval_b2.json'}")
