"""AdaptiveScan core package (braintumor).

An Adaptive Multi-Pathway Framework for Brain MRI Classification and
Segmentation.

Kept intentionally light at import time: heavy submodules (pipeline,
segmentation, fusion) are imported explicitly by callers, so importing the
package itself stays cheap. Only package-level metadata lives here.
"""

__version__ = "1.0.0"
