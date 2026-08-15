"""braintumor/adaptive_sam.py - Adaptive, feedback-persistent MedSAM.

Addresses three defects of a static box-prompted MedSAM tier:

  S1  Dynamic weight modulation. LoRA adapters are injected into the MASK
      DECODER only. The expensive ViT image encoder is frozen and its embedding
      is cached, so an online update touches ~1e5-1e6 parameters over a
      pre-computed embedding -- the reason a bounded update fits an interactive
      latency budget. Base weights are never mutated (LoRA is additive), so
      adaptation is always revertible.

  S2  Feedback memory with embedding-keyed retrieval. A perceptual hash is a
      DUPLICATE detector; it cannot retrieve a structurally similar adjacent
      slice. We key the buffer on a pooled image embedding and retrieve by
      cosine similarity, then inject the neighbour's clinician mask through
      SAM's native low-resolution ``mask_input`` channel as a dense spatial
      prior. This generalizes a correction with zero gradient steps.

  S3  Loss shaped for diffuse boundaries. Focal-Tversky (alpha > beta) penalizes
      FALSE NEGATIVES, countering the systematic under-segmentation of diffuse,
      low-contrast lesions; a distance-transform boundary term sharpens the
      delineation that a region-only Dice loss ignores.

Measurement integrity
---------------------
Learning velocity is computed PREQUENTIALLY (test-then-train): the agreement
D_k = Dice(M_k, Y_k) is recorded from the model's PRE-correction prediction on
slice k, with the adapter having seen only slices < k. Scoring after adapting on
the same mask is circular and converges to 1.0 by construction; this module
refuses to report that quantity.

Entry points requested by the pipeline spec:
    AdaptiveMedSAM.predict_segmentation(...)
    AdaptiveMedSAM.register_clinician_feedback(...)
(These wrap the project's existing ``segmentation_sam.SamSegmenter`` backend.)
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    _TORCH = True
except Exception:                                    # torch optional at import
    _TORCH = False
    nn = object                                      # type: ignore


# ===========================================================================
# S1. LoRA - low-rank additive weight modulation
# ===========================================================================
class LoRALinear(nn.Module):
    """Wrap a frozen ``nn.Linear`` with a trainable low-rank update.

        y = W0 x + b  +  (alpha / r) * B(A x)

    ``W0`` is frozen; only ``A`` and ``B`` receive gradients. ``B`` is zero-
    initialized so the wrapped layer is an exact identity at construction --
    adaptation therefore starts from the pristine model and can be reverted by
    :meth:`reset` or disabled by :attr:`enabled`.
    """

    def __init__(self, base: "nn.Linear", rank: int = 4, alpha: float = 8.0,
                 dropout: float = 0.0):
        super().__init__()
        if rank <= 0:
            raise ValueError("rank must be positive")
        self.base = base
        for p in self.base.parameters():
            p.requires_grad_(False)
        self.rank = int(rank)
        self.scaling = float(alpha) / float(rank)
        self.enabled = True
        self.drop = nn.Dropout(dropout) if dropout > 0 else nn.Identity()
        self.A = nn.Parameter(torch.zeros(self.rank, base.in_features))
        self.B = nn.Parameter(torch.zeros(base.out_features, self.rank))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))   # B stays zero
        self.A.requires_grad_(True)
        self.B.requires_grad_(True)

    def forward(self, x):
        out = self.base(x)
        if not self.enabled:
            return out
        return out + F.linear(F.linear(self.drop(x), self.A), self.B) * self.scaling

    @torch.no_grad()
    def reset(self) -> None:
        """Restore the exact pristine behaviour of the wrapped layer."""
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.B.zero_()

    @torch.no_grad()
    def delta_norm(self) -> float:
        """Frobenius norm of the effective update, for drift monitoring."""
        return float(torch.linalg.matrix_norm(self.B @ self.A) * self.scaling)


def inject_lora(module: "nn.Module", targets: Sequence[str] = ("q_proj", "k_proj",
                "v_proj", "out_proj", "lin1", "lin2"), rank: int = 4,
                alpha: float = 8.0) -> List["LoRALinear"]:
    """Replace every ``nn.Linear`` whose attribute name matches ``targets`` with a
    :class:`LoRALinear`. Name matching (rather than hard-coded paths) keeps this
    robust across transformers versions. Returns the injected adapters."""
    injected: List[LoRALinear] = []
    for name, child in list(module.named_children()):
        if isinstance(child, nn.Linear) and any(t in name for t in targets):
            lora = LoRALinear(child, rank=rank, alpha=alpha)
            setattr(module, name, lora)
            injected.append(lora)
        else:
            injected.extend(inject_lora(child, targets, rank, alpha))
    return injected


# ===========================================================================
# S3. Losses for diffuse, low-contrast delineation
# ===========================================================================
def focal_tversky_loss(logits, target, alpha: float = 0.7, beta: float = 0.3,
                       gamma: float = 0.75, eps: float = 1e-6):
    """Focal-Tversky loss.

    ``TI = TP / (TP + alpha*FN + beta*FP)``. Choosing ``alpha > beta`` penalizes
    FALSE NEGATIVES more heavily, which directly counteracts the systematic
    under-segmentation of diffuse, low-contrast lesions. ``gamma < 1`` focuses
    the gradient on hard (low-TI) cases. Reduces to Dice at alpha=beta=0.5,
    gamma=1.
    """
    p = torch.sigmoid(logits).flatten(1)
    g = target.flatten(1).to(p.dtype)
    tp = (p * g).sum(1)
    fn = ((1 - p) * g).sum(1)
    fp = (p * (1 - g)).sum(1)
    ti = (tp + eps) / (tp + alpha * fn + beta * fp + eps)
    return ((1.0 - ti).clamp_min(eps) ** gamma).mean()


def boundary_weight_map(target: "torch.Tensor", width: int = 5) -> "torch.Tensor":
    """Weight map emphasising pixels near the expert boundary.

    Uses a morphological gradient (dilate - erode) as a dependency-light
    surrogate for a distance transform: cheap, differentiation-free, and
    computed once per correction.
    """
    t = target.float()
    k = max(3, int(width) | 1)                       # force odd
    pad = k // 2
    dil = F.max_pool2d(t, k, stride=1, padding=pad)
    ero = -F.max_pool2d(-t, k, stride=1, padding=pad)
    band = (dil - ero).clamp(0, 1)
    return 1.0 + 4.0 * band                          # 5x weight on the boundary


def boundary_bce(logits, target, width: int = 5):
    """Boundary-weighted BCE: sharpens delineation that a region-only overlap
    loss is blind to."""
    w = boundary_weight_map(target, width)
    return F.binary_cross_entropy_with_logits(logits, target.float(), weight=w)


def combined_loss(logits, target, w_ft: float = 1.0, w_bd: float = 0.5,
                  **ft_kw):
    """Region term (Focal-Tversky) + boundary term. Returns (loss, components)."""
    ft = focal_tversky_loss(logits, target, **ft_kw)
    bd = boundary_bce(logits, target)
    return w_ft * ft + w_bd * bd, {"focal_tversky": float(ft), "boundary_bce": float(bd)}


@torch.no_grad()
def dice_score(pred_bin, target_bin, eps: float = 1e-8) -> float:
    """Hard Dice between two binary tensors."""
    p = (pred_bin > 0).flatten().float()
    g = (target_bin > 0).flatten().float()
    inter = (p * g).sum()
    denom = p.sum() + g.sum()
    if float(denom) == 0.0:
        return 1.0                                   # both empty: true negative
    return float((2 * inter + eps) / (denom + eps))


# ===========================================================================
# S2. Feedback memory - embedding-keyed retrieval of past corrections
# ===========================================================================
@dataclass
class MemoryItem:
    key: np.ndarray                 # L2-normalized pooled embedding descriptor
    mask_lowres: np.ndarray         # (256,256) float logits -> SAM mask_input
    meta: Dict = field(default_factory=dict)


class FeedbackMemory:
    """Persistent buffer of clinician corrections, retrievable by *structural
    similarity* rather than exact duplication.

    A perceptual hash answers "have I seen this exact slice?". This buffer
    answers "have I seen a slice that looks like this?", which is the query that
    matters for an adjacent slice in the same volume.
    """

    def __init__(self, path: Optional[Path] = None, capacity: int = 512):
        self.items: List[MemoryItem] = []
        self.capacity = int(capacity)
        self.path = Path(path) if path else None
        # save() writes <path>.npz + <path>.json, so probe those, not <path>.
        if self.path and self.path.with_suffix(".npz").exists():
            self.load()

    @staticmethod
    def descriptor(embedding: "torch.Tensor") -> np.ndarray:
        """Pool a SAM image embedding (B,C,H,W) into an L2-normalized vector."""
        with torch.no_grad():
            v = embedding.mean(dim=(-2, -1)).flatten().float()
            v = v / (v.norm() + 1e-8)
        return v.cpu().numpy().astype(np.float32)

    def add(self, key: np.ndarray, mask_lowres: np.ndarray, meta: Dict) -> None:
        self.items.append(MemoryItem(key=key, mask_lowres=mask_lowres.astype(np.float32),
                                     meta=dict(meta)))
        if len(self.items) > self.capacity:
            self.items.pop(0)                        # FIFO eviction
        if self.path:
            self.save()

    def retrieve(self, key: np.ndarray, threshold: float = 0.92
                 ) -> Optional[Tuple[MemoryItem, float]]:
        """Nearest correction by cosine similarity, or None below ``threshold``.
        The threshold is deliberately strict: a wrong prior is worse than none."""
        if not self.items:
            return None
        K = np.stack([it.key for it in self.items])
        sims = K @ key.astype(np.float32)
        i = int(np.argmax(sims))
        return (self.items[i], float(sims[i])) if float(sims[i]) >= threshold else None

    def sample_replay(self, n: int) -> List[MemoryItem]:
        """Random past corrections, mixed into an update to blunt forgetting."""
        if not self.items or n <= 0:
            return []
        idx = np.random.choice(len(self.items), size=min(n, len(self.items)),
                               replace=False)
        return [self.items[int(i)] for i in idx]

    # ---- persistence -----------------------------------------------------
    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            self.path.with_suffix(".npz"),
            keys=np.stack([it.key for it in self.items]) if self.items else np.empty((0,)),
            masks=np.stack([it.mask_lowres for it in self.items]) if self.items else np.empty((0,)),
        )
        self.path.with_suffix(".json").write_text(
            json.dumps([it.meta for it in self.items], indent=2, default=str),
            encoding="utf-8")

    def load(self) -> None:
        npz, js = self.path.with_suffix(".npz"), self.path.with_suffix(".json")
        if not (npz.exists() and js.exists()):
            return
        d = np.load(npz)
        metas = json.loads(js.read_text(encoding="utf-8"))
        self.items = [MemoryItem(k, m, mt) for k, m, mt
                      in zip(d["keys"], d["masks"], metas)]


# ===========================================================================
# Prequential learning velocity
# ===========================================================================
class VelocityTracker:
    """Prequential (test-then-train) learning velocity.

    Each D_k must be the agreement of the model's PRE-correction prediction on
    slice k against the clinician boundary for slice k, with adaptation having
    consumed only slices < k. Post-adaptation self-agreement is circular and is
    never recorded here.
    """

    def __init__(self):
        self.dice: List[float] = []

    def record_pre_correction(self, d: float) -> None:
        self.dice.append(float(d))

    def velocity(self) -> Dict[str, Optional[float]]:
        n = len(self.dice)
        if n < 2:
            return {"n": n, "v_l": None, "net_gain": None, "improving": None,
                    "note": "at least two prequential observations are required"}
        deltas = [self.dice[i + 1] - self.dice[i] for i in range(n - 1)]
        v = float(np.mean(deltas))
        return {"n": n, "v_l": round(v, 5),
                "net_gain": round(self.dice[-1] - self.dice[0], 5),
                "improving": bool(v > 0), "series": [round(x, 4) for x in self.dice]}


# ===========================================================================
# The adaptive segmenter
# ===========================================================================
class AdaptiveMedSAM:
    """MedSAM with cached image embeddings, a feedback memory, and bounded
    online LoRA adaptation of the mask decoder.

    ``sam`` / ``processor`` are a HuggingFace ``SamModel`` / ``SamProcessor``
    pair (as constructed by ``segmentation_sam.SamSegmenter``).
    """

    def __init__(self, sam, processor, device: str = "cpu", *, rank: int = 4,
                 alpha: float = 8.0, lr: float = 1e-3, memory_path: Optional[Path] = None,
                 max_delta_norm: float = 8.0):
        if not _TORCH:
            raise RuntimeError("PyTorch is required for AdaptiveMedSAM")
        self.sam, self.processor, self.device = sam, processor, device
        self.sam.to(device)

        # Freeze the whole model, then re-open ONLY the decoder adapters.
        for p in self.sam.parameters():
            p.requires_grad_(False)
        decoder = getattr(self.sam, "mask_decoder", self.sam)
        self.adapters = inject_lora(decoder, rank=rank, alpha=alpha)
        self.sam.to(device)
        params = [p for a in self.adapters for p in (a.A, a.B)]
        self.opt = torch.optim.AdamW(params, lr=lr, weight_decay=1e-4) if params else None
        self.n_adapted = sum(p.numel() for p in params)

        self.memory = FeedbackMemory(memory_path)
        self.velocity = VelocityTracker()
        self.max_delta_norm = float(max_delta_norm)
        self._emb_cache: Dict[str, "torch.Tensor"] = {}

    # ---- embedding (expensive; computed once per slice) -------------------
    def _embed(self, image_rgb: np.ndarray, cache_key: Optional[str] = None):
        if cache_key and cache_key in self._emb_cache:
            return self._emb_cache[cache_key]
        inputs = self.processor(image_rgb, return_tensors="pt").to(self.device)
        with torch.no_grad():
            emb = self.sam.get_image_embeddings(inputs["pixel_values"])
        if cache_key:
            self._emb_cache[cache_key] = emb
        return emb

    def _decode(self, emb, boxes=None, points=None, mask_input=None,
                grad: bool = False, orig_hw: Optional[Tuple[int, int]] = None):
        """Run prompt encoder + mask decoder over a PRE-COMPUTED embedding.

        SAM's prompt encoder operates in the model's 1024-px input space, whereas
        clinical boxes and points arrive in the ORIGINAL slice coordinates. We
        rescale them by ``s = 1024 / max(H, W)`` -- the exact factor of SAM's
        longest-side resize -- so a prompt computed on, e.g., a 260-px slice maps
        to the correct region of the 1024-px embedding. Passing an unscaled box
        would silently collapse the prompt into the top-left corner and destroy
        segmentation accuracy while a 1024-px smoke test still looked correct.

        ``mask_input`` is a 256x256 low-resolution prompt already in SAM's mask
        space and is therefore NOT rescaled. With ``orig_hw=None`` the coordinates
        are assumed to already be in 1024-space (``s=1``), preserving prior
        behaviour for callers that pre-scale.
        """
        kw = {"image_embeddings": emb, "multimask_output": False}
        s = (1.0 if orig_hw is None
             else 1024.0 / float(max(int(orig_hw[0]), int(orig_hw[1]))))
        if boxes is not None:
            b = [float(boxes[0]) * s, float(boxes[1]) * s,
                 float(boxes[2]) * s, float(boxes[3]) * s]
            kw["input_boxes"] = torch.as_tensor([[b]], device=self.device,
                                                dtype=torch.float32)
        if points is not None:
            pts = [[float(px) * s, float(py) * s] for (px, py) in points]
            kw["input_points"] = torch.as_tensor([[pts]], device=self.device,
                                                 dtype=torch.float32)
        if mask_input is not None:
            kw["input_masks"] = mask_input           # 256x256 prompt: no rescale
        ctx = torch.enable_grad() if grad else torch.no_grad()
        with ctx:
            out = self.sam(**kw)
        return out.pred_masks[:, 0]                  # (B,1,H,W) low-res logits

    # ---- S2: retrieval-conditioned inference ------------------------------
    def predict_segmentation(self, image_rgb: np.ndarray, box_xyxy=None,
                             points=None, *, cache_key: Optional[str] = None,
                             use_memory: bool = True, sim_threshold: float = 0.92,
                             out_size: Optional[Tuple[int, int]] = None) -> Dict:
        """Segment a slice, conditioning on the nearest past correction when one
        is structurally similar enough. Returns mask, logits and provenance."""
        t0 = time.perf_counter()
        emb = self._embed(image_rgb, cache_key)
        desc = FeedbackMemory.descriptor(emb)

        prior, sim = None, None
        if use_memory:
            hit = self.memory.retrieve(desc, threshold=sim_threshold)
            if hit is not None:
                item, sim = hit
                prior = torch.as_tensor(item.mask_lowres, device=self.device
                                        ).view(1, 1, *item.mask_lowres.shape).float()

        logits = self._decode(emb, boxes=box_xyxy, points=points, mask_input=prior,
                              orig_hw=image_rgb.shape[:2])
        H, W = out_size or image_rgb.shape[:2]
        up = F.interpolate(logits.unsqueeze(0) if logits.dim() == 3 else logits,
                           size=(H, W), mode="bilinear", align_corners=False)
        mask = (torch.sigmoid(up)[0, 0] > 0.5).cpu().numpy().astype(np.uint8)
        return {"mask": mask,
                "logits_lowres": logits.detach().cpu().numpy(),
                "descriptor": desc,
                "memory_prior_used": prior is not None,
                "memory_similarity": sim,
                "adapters_active": bool(self.adapters),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2)}

    # ---- S1+S3: bounded online adaptation ---------------------------------
    def register_clinician_feedback(self, image_rgb: np.ndarray,
                                    corrected_mask: np.ndarray, *,
                                    box_xyxy=None, cache_key: Optional[str] = None,
                                    steps: int = 4, replay: int = 2,
                                    latency_budget_ms: float = 200.0) -> Dict:
        """Persist a correction and adapt the decoder within a latency budget.

        Order of operations is deliberate and must not be rearranged:
          1. PREQUENTIAL score  -- the model predicts BEFORE it sees the answer,
             giving an honest D_k for the learning-velocity series.
          2. Commit to memory   -- immediate, gradient-free generalization.
          3. Bounded LoRA steps -- durable adaptation over the cached embedding,
             mixed with replay and stopped at the latency budget.
        """
        t0 = time.perf_counter()
        emb = self._embed(image_rgb, cache_key)
        H, W = corrected_mask.shape[:2]
        img_hw = image_rgb.shape[:2]                  # box coordinate space
        target_full = torch.as_tensor((corrected_mask > 0).astype(np.float32),
                                      device=self.device).view(1, 1, H, W)

        # --- 1. prequential agreement (pre-correction, non-circular) --------
        pre = self._decode(emb, boxes=box_xyxy, orig_hw=img_hw)
        pre_up = F.interpolate(pre.unsqueeze(0) if pre.dim() == 3 else pre,
                               size=(H, W), mode="bilinear", align_corners=False)
        d_pre = dice_score((torch.sigmoid(pre_up) > 0.5).float(), target_full)
        self.velocity.record_pre_correction(d_pre)

        # --- 2. immediate, gradient-free generalization --------------------
        lowres = F.interpolate(target_full, size=(256, 256), mode="bilinear",
                               align_corners=False)
        lowres_logits = (lowres * 2.0 - 1.0) * 8.0    # {0,1} -> signed logits
        desc = FeedbackMemory.descriptor(emb)
        self.memory.add(desc, lowres_logits[0, 0].cpu().numpy(),
                        {"dice_pre_correction": round(d_pre, 4),
                         "cache_key": cache_key, "shape": [int(H), int(W)]})

        # --- 3. bounded LoRA adaptation ------------------------------------
        trace, used = [], 0
        if self.opt is not None:
            replay_items = self.memory.sample_replay(replay)
            for _ in range(max(0, int(steps))):
                if (time.perf_counter() - t0) * 1000 >= latency_budget_ms:
                    break                            # hard interactive guarantee
                self.opt.zero_grad(set_to_none=True)
                logit = self._decode(emb, boxes=box_xyxy, grad=True, orig_hw=img_hw)
                logit = F.interpolate(logit.unsqueeze(0) if logit.dim() == 3 else logit,
                                      size=(H, W), mode="bilinear", align_corners=False)
                loss, comp = combined_loss(logit, target_full)
                for it in replay_items:              # anti-forgetting replay
                    rt = torch.as_tensor(it.mask_lowres, device=self.device
                                         ).view(1, 1, 256, 256)
                    loss = loss + 0.25 * focal_tversky_loss(
                        F.interpolate(logit, size=(256, 256), mode="bilinear",
                                      align_corners=False), (rt > 0).float())
                loss.backward()
                torch.nn.utils.clip_grad_norm_(
                    [p for a in self.adapters for p in (a.A, a.B)], 1.0)
                self.opt.step()
                trace.append({"loss": float(loss), **comp})
                used += 1
            self._clamp_drift()

        return {"dice_pre_correction": round(d_pre, 4),
                "steps_taken": used,
                "loss_trace": trace,
                "adapted_parameters": int(self.n_adapted),
                "memory_size": len(self.memory.items),
                "velocity": self.velocity.velocity(),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
                "note": "dice_pre_correction is prequential; post-adaptation "
                        "self-agreement is circular and is not reported."}

    # ---- safety ----------------------------------------------------------
    @torch.no_grad()
    def _clamp_drift(self) -> None:
        """Bound the cumulative adapter update so online steps cannot drift the
        decoder arbitrarily far from the validated base model."""
        for a in self.adapters:
            n = a.delta_norm()
            if n > self.max_delta_norm:
                a.B.mul_(self.max_delta_norm / (n + 1e-8))

    def reset_adapters(self) -> None:
        """Revert to the pristine, validated MedSAM weights."""
        for a in self.adapters:
            a.reset()

    def set_adapters(self, enabled: bool) -> None:
        for a in self.adapters:
            a.enabled = bool(enabled)
