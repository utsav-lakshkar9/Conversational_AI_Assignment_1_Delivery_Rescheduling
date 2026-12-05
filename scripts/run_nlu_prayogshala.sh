#!/usr/bin/env bash
# Run from any directory with the desired Python environment activated.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PYTHON="${PYTHON:-python}"
OUT="$(mktemp -d "${TMPDIR:-/tmp}/nlu-prayogshala-XXXXXXXX")"
export NLU_EVIDENCE_DIR="$OUT"
export MPLBACKEND=Agg
export MPLCONFIGDIR="$OUT/matplotlib"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
trap 'echo "Evidence directory: $OUT (copy before terminating lab)"' EXIT
exec > >(tee "$OUT/session.log") 2>&1
echo "=== Environment ==="
date -Iseconds
hostname
git rev-parse HEAD
"$PYTHON" --version
"$PYTHON" -m pip check
"$PYTHON" -m pip freeze > "$OUT/packages.txt"
echo "=== Model verification ==="
"$PYTHON" - <<'PY'
import warnings
import sklearn
from sklearn.exceptions import InconsistentVersionWarning
from nlu.intent_classifier import IntentClassifier
from nlu.nlu_pipeline import parse_message

warnings.simplefilter("error", InconsistentVersionWarning)
print("scikit-learn:", sklearn.__version__)
model = IntentClassifier()
print(model.predict("Track my shipment TRK1001"))
result = parse_message("Reschedule TRK1001 to tomorrow afternoon",
                       reference_date="2026-12-04")
print(result)
assert result["intent"] == "reschedule_delivery"
assert result["entities"] == {
    "tracking_id": "TRK1001", "delivery_date": "2026-12-05",
    "time_slot": "14:00-16:00"
}
PY
echo "=== Tests and core coverage ==="
tests=(
 tests/test_preprocessing.py
 tests/test_intent_classifier.py
 tests/test_date_parser.py
 tests/test_entity_extractor.py
 tests/test_intent_rules.py
 tests/test_nlu_pipeline.py
 tests/test_nlu_evaluation.py
 tests/test_nlu_regression.py
 tests/test_nlu_confirmation.py
 tests/test_intent_classifier_lifecycle.py
 tests/test_nlu_quality_assurance.py
 tests/test_nlu_supplemental_evaluation.py
)
export COVERAGE_FILE="$OUT/.coverage"
"$PYTHON" -m pytest "${tests[@]}" -q -o cache_dir="$OUT/pytest_cache" \
 --cov=nlu --cov-report=term-missing \
 --cov-report=json:"$OUT/coverage_core.json" \
 --junitxml="$OUT/unit_test_results.xml" --cov-fail-under=85
echo "=== Held-out and supplemental evaluation ==="
"$PYTHON" - <<'PY'
import os
from pathlib import Path
from evaluation import nlu_evaluation as primary
from evaluation import nlu_supplemental_evaluation as supplemental

out = Path(os.environ["NLU_EVIDENCE_DIR"])
for module, name in [(primary, "heldout"), (supplemental, "supplemental")]:
    module.RESULTS_DIR = out / name
    module.PLOTS_DIR = module.RESULTS_DIR / "plots"
    module.main()
    summary = module.RESULTS_DIR / (
        "evaluation_summary.json" if name == "heldout"
        else "supplemental_summary.json"
    )
    print(summary.read_text())
PY
echo "=== Repository status ==="
git status --short
echo "=== Verification completed ==="
echo "For the recorded interactive demo: $PYTHON -m demo.demo_nlu"
echo "Copy the evidence directory to your local machine before stopping the lab."
