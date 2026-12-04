import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    precision_recall_fscore_support,
)

from nlu.nlu_pipeline import NLUPipeline

# Use a non-interactive backend for report generation.
plt.switch_backend("Agg")

ROOT_DIR = Path(__file__).resolve().parents[1]

TEST_PATH = ROOT_DIR / "data" / "nlu_splits" / "test.json"
EDGE_PATH = ROOT_DIR / "data" / "nlu_edge_cases.json"

RESULTS_DIR = ROOT_DIR / "evaluation" / "nlu_results"
PLOTS_DIR = RESULTS_DIR / "plots"

REFERENCE_DATE = "2026-12-04"

ENTITY_NAMES = [
    "tracking_id",
    "delivery_date",
    "time_slot",
]

INTENT_LABELS = [
    "cancel",
    "check_delay",
    "confirm",
    "correct_details",
    "greeting",
    "out_of_scope",
    "provide_details",
    "reschedule_delivery",
    "track_shipment",
    "unknown",
]

# Independent reference mappings for synthetic annotations.
GOLD_DATE_OFFSETS = {
    "today": 0,
    "tomorrow": 1,
    "day after tomorrow": 2,
    "yesterday": -1,
    "friday": 0,
    "saturday": 1,
    "sunday": 2,
    "monday": 3,
    "tuesday": 4,
    "wednesday": 5,
    "thursday": 6,
    "next monday": 3,
    "next tuesday": 4,
    "next wednesday": 5,
    "next thursday": 6,
    "next friday": 7,
    "next saturday": 1,
    "next sunday": 2,
}

GOLD_TIME_SLOTS = {
    "morning": "10:00-12:00",
    "afternoon": "14:00-16:00",
    "evening": "16:00-18:00",
    "10 am to 12 pm": "10:00-12:00",
    "2 pm to 4 pm": "14:00-16:00",
    "4 pm to 6 pm": "16:00-18:00",
    "10:00-12:00": "10:00-12:00",
    "14:00-16:00": "14:00-16:00",
    "16:00-18:00": "16:00-18:00",
}


def load_json(path):
    """Load a JSON file."""

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data, path):
    """Save a JSON report."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def file_sha256(path):
    """Generate a reproducibility fingerprint."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def complete_entities(entities):
    """Represent missing entity values as None."""

    return {name: entities.get(name) for name in ENTITY_NAMES}


def normalize_gold_entities(raw_entities):
    """Normalize reference annotations independently of NLU."""

    expected = complete_entities({})
    issues = {}

    reference = date.fromisoformat(REFERENCE_DATE)

    tracking_id = raw_entities.get("tracking_id")

    if tracking_id:
        expected["tracking_id"] = tracking_id.upper()

    raw_date = raw_entities.get("delivery_date")

    if raw_date:

        key = raw_date.strip().lower()

        if key in {"next week", "next month"}:

            issues["delivery_date"] = "ambiguous"

        elif key in GOLD_DATE_OFFSETS:

            normalized = reference + timedelta(days=GOLD_DATE_OFFSETS[key])

            if normalized < reference:
                issues["delivery_date"] = "past_date"
            else:
                expected["delivery_date"] = normalized.isoformat()

        else:

            try:
                normalized = date.fromisoformat(key)

            except ValueError as error:

                raise ValueError(
                    f"Unmapped gold date annotation: {raw_date}"
                ) from error

            if normalized < reference:
                issues["delivery_date"] = "past_date"
            else:
                expected["delivery_date"] = normalized.isoformat()

    raw_slot = raw_entities.get("time_slot")

    if raw_slot:

        key = raw_slot.strip().lower()

        if key not in GOLD_TIME_SLOTS:

            raise ValueError(f"Unmapped gold time slot: {raw_slot}")

        expected["time_slot"] = GOLD_TIME_SLOTS[key]

    return expected, issues


def evaluate_test_dataset(pipeline, records):
    """Generate predictions for the held-out dataset."""

    rows = []

    for record in records:

        expected_entities, expected_issues = normalize_gold_entities(record["entities"])

        start = perf_counter()

        result = pipeline.parse(
            record["text"],
            reference_date=REFERENCE_DATE,
        )

        latency_ms = (perf_counter() - start) * 1000

        predicted_entities = result["entities"]

        row = {
            "id": record["id"],
            "text": record["text"],
            "expected_intent": record["intent"],
            "ml_intent": result["ml_intent"],
            "hybrid_intent": result["intent"],
            "intent_source": result["intent_source"],
            "ml_confidence": result["ml_confidence"],
            "ml_correct": (result["ml_intent"] == record["intent"]),
            "hybrid_correct": (result["intent"] == record["intent"]),
            "entity_exact_match": (expected_entities == predicted_entities),
            "expected_entity_count": sum(
                value is not None for value in expected_entities.values()
            ),
            "expected_issues": json.dumps(expected_issues, sort_keys=True),
            "predicted_issues": json.dumps(result["entity_issues"], sort_keys=True),
            "issues_correct": (expected_issues == result["entity_issues"]),
            "latency_ms": latency_ms,
        }

        for entity in ENTITY_NAMES:

            row[f"expected_{entity}"] = expected_entities[entity]

            row[f"predicted_{entity}"] = predicted_entities[entity]

        rows.append(row)

    return pd.DataFrame(rows)


def calculate_intent_metrics(expected, predicted):
    """Calculate intent classification metrics."""

    precision, recall, f1, _ = precision_recall_fscore_support(
        expected,
        predicted,
        labels=INTENT_LABELS,
        average="macro",
        zero_division=0,
    )

    _, _, weighted_f1, _ = precision_recall_fscore_support(
        expected,
        predicted,
        labels=INTENT_LABELS,
        average="weighted",
        zero_division=0,
    )

    return {
        "accuracy": float(accuracy_score(expected, predicted)),
        "macro_precision": float(precision),
        "macro_recall": float(recall),
        "macro_f1": float(f1),
        "weighted_f1": float(weighted_f1),
    }


def safe_divide(numerator, denominator):
    """Handle undefined metric denominators."""

    if denominator == 0:
        return 0.0

    return float(numerator / denominator)


def calculate_entity_metrics(predictions):
    """Evaluate normalized entity extraction."""

    rows = []

    total_tp = 0
    total_fp = 0
    total_fn = 0

    for entity in ENTITY_NAMES:

        tp = 0
        fp = 0
        fn = 0

        expected_count = 0
        correct_count = 0

        expected_column = predictions[f"expected_{entity}"]

        predicted_column = predictions[f"predicted_{entity}"]

        for expected, predicted in zip(
            expected_column,
            predicted_column,
        ):

            expected = None if pd.isna(expected) else expected

            predicted = None if pd.isna(predicted) else predicted

            if expected is not None:
                expected_count += 1

            if expected is not None and expected == predicted:

                tp += 1
                correct_count += 1

            else:

                if predicted is not None:
                    fp += 1

                if expected is not None:
                    fn += 1

        precision = safe_divide(tp, tp + fp)
        recall = safe_divide(tp, tp + fn)

        f1 = safe_divide(
            2 * precision * recall,
            precision + recall,
        )

        rows.append(
            {
                "entity": entity,
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn,
                "support": expected_count,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "normalization_accuracy": safe_divide(
                    correct_count,
                    expected_count,
                ),
            }
        )

        total_tp += tp
        total_fp += fp
        total_fn += fn

    precision = safe_divide(total_tp, total_tp + total_fp)

    recall = safe_divide(total_tp, total_tp + total_fn)

    rows.append(
        {
            "entity": "micro_average",
            "true_positives": total_tp,
            "false_positives": total_fp,
            "false_negatives": total_fn,
            "support": total_tp + total_fn,
            "precision": precision,
            "recall": recall,
            "f1": safe_divide(
                2 * precision * recall,
                precision + recall,
            ),
            "normalization_accuracy": recall,
        }
    )

    return pd.DataFrame(rows)


def evaluate_edge_cases(pipeline, records):
    """Evaluate manually specified challenge scenarios."""

    rows = []

    for record in records:

        result = pipeline.parse(
            record["text"],
            reference_date=REFERENCE_DATE,
        )

        expected_entities = complete_entities(record["expected_entities"])

        expected_issues = record["expected_issues"]

        intent_correct = result["intent"] == record["expected_intent"]

        entities_correct = result["entities"] == expected_entities

        issues_correct = result["entity_issues"] == expected_issues

        passed = intent_correct and entities_correct and issues_correct

        rows.append(
            {
                "id": record["id"],
                "category": record["category"],
                "text": record["text"],
                "expected_intent": record["expected_intent"],
                "predicted_intent": result["intent"],
                "expected_entities": json.dumps(
                    expected_entities,
                    sort_keys=True,
                ),
                "predicted_entities": json.dumps(
                    result["entities"],
                    sort_keys=True,
                ),
                "expected_issues": json.dumps(
                    expected_issues,
                    sort_keys=True,
                ),
                "predicted_issues": json.dumps(
                    result["entity_issues"],
                    sort_keys=True,
                ),
                "intent_correct": intent_correct,
                "entities_correct": entities_correct,
                "issues_correct": issues_correct,
                "passed": passed,
            }
        )

    return pd.DataFrame(rows)


def calculate_latency_metrics(predictions):
    """Summarize warm pipeline inference latency."""

    latencies = predictions["latency_ms"].to_numpy()

    return {
        "unit": "milliseconds",
        "samples": int(len(latencies)),
        "mean": float(np.mean(latencies)),
        "median": float(np.median(latencies)),
        "minimum": float(np.min(latencies)),
        "maximum": float(np.max(latencies)),
        "p95": float(np.percentile(latencies, 95)),
    }


def save_classification_reports(predictions):
    """Save per-intent classification reports."""

    reports = []

    for model, column in [
        ("ML Baseline", "ml_intent"),
        ("Hybrid NLU", "hybrid_intent"),
    ]:

        report = classification_report(
            predictions["expected_intent"],
            predictions[column],
            labels=INTENT_LABELS,
            output_dict=True,
            zero_division=0,
        )

        frame = pd.DataFrame(report).transpose()

        frame.index.name = "intent"
        frame = frame.reset_index()

        frame.insert(0, "model", model)

        reports.append(frame)

    pd.concat(
        reports,
        ignore_index=True,
    ).to_csv(
        RESULTS_DIR / "intent_classification_report.csv",
        index=False,
    )


def save_confusion_matrix(
    expected,
    predicted,
    title,
    filename,
):
    """Generate a labelled confusion matrix."""

    fig, ax = plt.subplots(figsize=(12, 10))

    ConfusionMatrixDisplay.from_predictions(
        expected,
        predicted,
        labels=INTENT_LABELS,
        xticks_rotation=45,
        cmap="Blues",
        colorbar=False,
        ax=ax,
    )

    ax.set_title(title)

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR / filename,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)


def plot_intent_comparison(metrics):
    """Compare ML and hybrid classification metrics."""

    columns = [
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "weighted_f1",
    ]

    frame = metrics.set_index("model")[columns]

    ax = frame.transpose().plot(
        kind="bar",
        figsize=(11, 6),
        rot=0,
    )

    ax.set_title("ML Baseline vs Hybrid NLU")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.12)
    ax.grid(axis="y", alpha=0.25)

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.3f",
            padding=3,
            fontsize=8,
        )

    plt.tight_layout()

    plt.savefig(
        PLOTS_DIR / "intent_model_comparison.png",
        dpi=200,
    )

    plt.close()


def plot_entity_performance(metrics):
    """Plot normalized entity extraction performance."""

    frame = metrics.set_index("entity")[["precision", "recall", "f1"]]

    ax = frame.plot(
        kind="bar",
        figsize=(10, 6),
        rot=15,
    )

    ax.set_title("Entity Extraction Performance")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.12)
    ax.grid(axis="y", alpha=0.25)

    for container in ax.containers:

        ax.bar_label(
            container,
            fmt="%.3f",
            padding=3,
            fontsize=8,
        )

    plt.tight_layout()

    plt.savefig(
        PLOTS_DIR / "entity_performance.png",
        dpi=200,
    )

    plt.close()


def plot_latency(predictions):
    """Visualize inference latency distribution."""

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.hist(
        predictions["latency_ms"],
        bins=15,
        edgecolor="black",
    )

    ax.set_title("NLU Inference Latency Distribution")
    ax.set_xlabel("Latency (milliseconds)")
    ax.set_ylabel("Number of utterances")

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR / "inference_latency.png",
        dpi=200,
    )

    plt.close(fig)


def main():

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    PLOTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    test_records = load_json(TEST_PATH)
    edge_records = load_json(EDGE_PATH)

    print("\n========== FINAL NLU EVALUATION ==========")

    print(f"Reference date: {REFERENCE_DATE}")
    print(f"Held-out test records: {len(test_records)}")
    print(f"Edge-case records: {len(edge_records)}")

    start = perf_counter()

    pipeline = NLUPipeline()

    model_loading_ms = (perf_counter() - start) * 1000

    # Warm up the model before measuring inference latency.
    pipeline.parse(
        "Track TRK1001",
        reference_date=REFERENCE_DATE,
    )

    predictions = evaluate_test_dataset(
        pipeline,
        test_records,
    )

    predictions.to_csv(
        RESULTS_DIR / "test_predictions.csv",
        index=False,
    )

    ml_metrics = calculate_intent_metrics(
        predictions["expected_intent"],
        predictions["ml_intent"],
    )

    hybrid_metrics = calculate_intent_metrics(
        predictions["expected_intent"],
        predictions["hybrid_intent"],
    )

    intent_metrics = pd.DataFrame(
        [
            {
                "model": "ML Baseline",
                **ml_metrics,
            },
            {
                "model": "Hybrid NLU",
                **hybrid_metrics,
            },
        ]
    )

    intent_metrics.to_csv(
        RESULTS_DIR / "intent_metrics.csv",
        index=False,
    )

    save_classification_reports(predictions)

    entity_metrics = calculate_entity_metrics(predictions)

    entity_metrics.to_csv(
        RESULTS_DIR / "entity_metrics.csv",
        index=False,
    )

    entity_exact_match = float(predictions["entity_exact_match"].mean())

    multi_entity_records = predictions[predictions["expected_entity_count"] >= 2]

    multi_entity_accuracy = (
        float(multi_entity_records["entity_exact_match"].mean())
        if not multi_entity_records.empty
        else None
    )

    issue_accuracy = float(predictions["issues_correct"].mean())

    records_with_issues = predictions[predictions["expected_issues"] != "{}"]

    issue_case_accuracy = (
        float(records_with_issues["issues_correct"].mean())
        if not records_with_issues.empty
        else None
    )

    edge_results = evaluate_edge_cases(
        pipeline,
        edge_records,
    )

    edge_results.to_csv(
        RESULTS_DIR / "edge_case_results.csv",
        index=False,
    )

    edge_pass_rate = float(edge_results["passed"].mean())

    misclassified = predictions[
        (~predictions["ml_correct"]) | (~predictions["hybrid_correct"])
    ]

    misclassified.to_csv(
        RESULTS_DIR / "misclassified_examples.csv",
        index=False,
    )

    latency_metrics = calculate_latency_metrics(predictions)

    latency_metrics["model_loading_ms"] = model_loading_ms

    save_json(
        latency_metrics,
        RESULTS_DIR / "latency_metrics.json",
    )

    corrected_by_rules = int(
        ((~predictions["ml_correct"]) & predictions["hybrid_correct"]).sum()
    )

    harmed_by_rules = int(
        (predictions["ml_correct"] & (~predictions["hybrid_correct"])).sum()
    )

    rule_predictions = int((predictions["intent_source"] == "rule").sum())

    summary = {
        "reference_date": REFERENCE_DATE,
        "test_records": len(test_records),
        "test_dataset_sha256": file_sha256(TEST_PATH),
        "edge_dataset_sha256": file_sha256(EDGE_PATH),
        "ml_baseline": ml_metrics,
        "hybrid_nlu": hybrid_metrics,
        "accuracy_change_percentage_points": (
            hybrid_metrics["accuracy"] - ml_metrics["accuracy"]
        )
        * 100,
        "macro_f1_change": (hybrid_metrics["macro_f1"] - ml_metrics["macro_f1"]),
        "rule_predictions": rule_predictions,
        "ml_errors_corrected_by_rules": corrected_by_rules,
        "ml_correct_predictions_harmed": harmed_by_rules,
        "entity_exact_match_accuracy": entity_exact_match,
        "multi_entity_records": len(multi_entity_records),
        "multi_entity_exact_match_accuracy": (multi_entity_accuracy),
        "entity_issue_accuracy": issue_accuracy,
        "records_with_expected_issues": len(records_with_issues),
        "issue_case_accuracy": issue_case_accuracy,
        "entity_metrics": entity_metrics.to_dict(orient="records"),
        "edge_case_records": len(edge_records),
        "edge_cases_passed": int(edge_results["passed"].sum()),
        "edge_case_pass_rate": edge_pass_rate,
        "latency": latency_metrics,
    }

    save_json(
        summary,
        RESULTS_DIR / "evaluation_summary.json",
    )

    save_confusion_matrix(
        predictions["expected_intent"],
        predictions["ml_intent"],
        "ML Baseline Confusion Matrix",
        "ml_confusion_matrix.png",
    )

    save_confusion_matrix(
        predictions["expected_intent"],
        predictions["hybrid_intent"],
        "Hybrid NLU Confusion Matrix",
        "hybrid_confusion_matrix.png",
    )

    plot_intent_comparison(intent_metrics)
    plot_entity_performance(entity_metrics)
    plot_latency(predictions)

    print("\n========== INTENT CLASSIFICATION ==========")

    print(
        intent_metrics.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print("\n========== HYBRID RULE ANALYSIS ==========")

    print(f"Rule-based predictions: {rule_predictions}")
    print(f"ML errors corrected: {corrected_by_rules}")
    print(f"ML correct predictions harmed: {harmed_by_rules}")

    print("Accuracy change: " f"{summary['accuracy_change_percentage_points']:.2f} pp")

    print("Macro F1 change: " f"{summary['macro_f1_change']:.4f}")

    print("\n========== ENTITY EXTRACTION ==========")

    print(
        entity_metrics.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print(f"\nEntity exact-match accuracy: " f"{entity_exact_match:.4f}")

    print(f"Multi-entity records: " f"{len(multi_entity_records)}")

    print(f"Multi-entity exact-match accuracy: " f"{multi_entity_accuracy}")

    print(f"Entity issue accuracy: " f"{issue_accuracy:.4f}")

    print("\n========== EDGE-CASE EVALUATION ==========")

    print(
        edge_results[
            [
                "id",
                "category",
                "intent_correct",
                "entities_correct",
                "issues_correct",
                "passed",
            ]
        ].to_string(index=False)
    )

    print(
        f"\nEdge cases passed: " f"{summary['edge_cases_passed']}/{len(edge_records)}"
    )

    print(f"Edge-case pass rate: " f"{edge_pass_rate:.2%}")

    print("\n========== INFERENCE LATENCY ==========")

    for name, value in latency_metrics.items():

        if isinstance(value, float):
            print(f"{name}: {value:.4f}")
        else:
            print(f"{name}: {value}")

    print("\n========== GENERATED REPORTS ==========")

    print(f"Results directory: {RESULTS_DIR}")
    print(f"Plots directory: {PLOTS_DIR}")

    print("\nNLU EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
