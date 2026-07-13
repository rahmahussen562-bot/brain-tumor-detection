"""
test_llm_system.py - Standalone smoke test for the Multi-LLM Clinical Reporter.

Feeds dummy tumor metrics to braintumor.llm_reporter.MedicalReporter, runs all
three LLMs concurrently, synthesizes a consensus, and prints everything.

Runs with NO API keys (each reporter falls back to a clearly-labelled OFFLINE
TEMPLATE), so you can demo the logic + console output safely. Set the keys for
live LLM output:

    set OPENROUTER_API_KEY=sk-or-...      (Windows)   /   export OPENROUTER_API_KEY=...
    (optional)  set GROQ_API_KEY=...

    python test_llm_system.py
"""
import sys
from pathlib import Path

# make the project importable when run from anywhere
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from braintumor.llm_reporter import MedicalReporter


def _hr(title=""):
    print("\n" + "=" * 78)
    if title:
        print(title)
        print("=" * 78)


def main():
    dummy_metrics = {
        "prediction": "meningioma",
        "confidence": 0.934,
        "tumor_area_cm2": 7.4,
        "brain_coverage_pct": 15.4,
        "tumor_location": "right parietal region, superior; image-right (radiological)",
    }

    reporter = MedicalReporter(dummy_metrics)

    _hr("MULTI-LLM CLINICAL REPORTER - SMOKE TEST")
    print("Dummy metrics:")
    for k, v in dummy_metrics.items():
        print(f"  - {k}: {v}")
    print("\nProvider status (set keys for LIVE output):")
    for name, st in reporter.status().items():
        print(f"  - {name:24s}: {st}")

    # Generate all three reports + consensus (one async run).
    result = reporter.run_consensus()
    reports, consensus = result["reports"], result["consensus"]

    for name, text in reports.items():
        _hr(f"REPORT - {name}")
        print(text)

    _hr("FINAL CONSENSUS (synthesized by Claude 3.5 Sonnet)")
    print(consensus)
    _hr("DONE")


if __name__ == "__main__":
    main()
