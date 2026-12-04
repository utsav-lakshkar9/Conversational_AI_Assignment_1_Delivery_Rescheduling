import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from evaluation.nlu_evaluation import (
    calculate_intent_metrics,
    evaluate_edge_cases,
    file_sha256,
    load_json,
    safe_divide,
    save_json,
)
from nlu.entity_extractor import extract_time_slot
from nlu.nlu_pipeline import NLUPipeline

ROOT_DIR = Path(__file__).resolve().parents[1]

TIMESLOT_PATH = ROOT_DIR / "data" / "nlu_timeslot_evaluation.json"

UNSEEN_PATH = ROOT_DIR / "data" / "nlu_unseen_evaluation.json"

RESULTS_DIR = ROOT_DIR / "evaluation" / "nlu_results" / "supplemental"

PLOTS_DIR = RESULTS_DIR / "plots"


def evaluate_timeslots(records):
    """Evaluate time-slot values and validation statuses."""

    rows = []

    for record in records:

        result = extract_time_slot(record["text"])

        expected_slot = record["expected_slot"]
        expected_status = record["expected_status"]

        predicted_slot = result["value"]
        predicted_status = result["status"]

        value_correct = expected_slot == predicted_slot

        status_correct = expected_status == predicted_status

        rows.append(
            {
                "id": record["id"],
                "text": record["text"],
                "expected_slot": expected_slot,
                "predicted_slot": predicted_slot,
                "expected_status": expected_status,
                "predicted_status": predicted_status,
                "value_correct": value_correct,
                "status_correct": status_correct,
                "passed": (value_correct and status_correct),
            }
        )

    return pd.DataFrame(rows)


def calculate_timeslot_metrics(results):
    """Calculate exact-value extraction metrics."""

    tp = 0
    fp = 0
    fn = 0

    for row in results.itertuples(index=False):

        expected = row.expected_slot
        predicted = row.predicted_slot

        expected = None if pd.isna(expected) else expected

        predicted = None if pd.isna(predicted) else predicted

        if expected is not None and expected == predicted:

            tp += 1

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

    return {
        "records": len(results),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "support": tp + fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "normalization_accuracy": recall,
        "status_accuracy": float(results["status_correct"].mean()),
        "exact_value_accuracy": float(results["value_correct"].mean()),
        "passed": int(results["passed"].sum()),
        "pass_rate": float(results["passed"].mean()),
    }


def calculate_status_metrics(results):
    """Summarize results by expected validation status."""

    rows = []

    for status in [
        "valid",
        "ambiguous",
        "invalid",
        "missing",
    ]:

        subset = results[results["expected_status"] == status]

        rows.append(
            {
                "status": status,
                "records": len(subset),
                "passed": int(subset["passed"].sum()),
                "pass_rate": (
                    float(subset["passed"].mean()) if not subset.empty else None
                ),
            }
        )

    return pd.DataFrame(rows)


def plot_timeslot_metrics(metrics):
    """Generate time-slot performance visualization."""

    labels = [
        "Precision",
        "Recall",
        "F1",
        "Status accuracy",
        "Pass rate",
    ]

    values = [
        metrics["precision"],
        metrics["recall"],
        metrics["f1"],
        metrics["status_accuracy"],
        metrics["pass_rate"],
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(labels, values)

    ax.set_title("Supplemental Time-Slot Evaluation")

    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.15)
    ax.grid(axis="y", alpha=0.25)

    ax.bar_label(
        bars,
        fmt="%.3f",
        padding=4,
    )

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR / "timeslot_performance.png",
        dpi=200,
    )

    plt.close(fig)


def plot_status_performance(metrics):
    """Generate validation-status performance chart."""

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        metrics["status"],
        metrics["pass_rate"],
    )

    ax.set_title("Time-Slot Validation Performance")

    ax.set_ylabel("Pass rate")
    ax.set_ylim(0, 1.15)
    ax.grid(axis="y", alpha=0.25)

    ax.bar_label(
        bars,
        fmt="%.3f",
        padding=4,
    )

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR / "timeslot_status_performance.png",
        dpi=200,
    )

    plt.close(fig)


def plot_unseen_performance(results):
    """Visualize supplemental conversation results."""

    metrics = {
        "Intent": results["intent_correct"].mean(),
        "Entities": results["entities_correct"].mean(),
        "Issues": results["issues_correct"].mean(),
        "Overall": results["passed"].mean(),
    }

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        list(metrics),
        list(metrics.values()),
    )

    ax.set_title("Supplemental Conversational Evaluation")

    ax.set_ylabel("Accuracy")
    ax.set_ylim(0, 1.15)
    ax.grid(axis="y", alpha=0.25)

    ax.bar_label(
        bars,
        fmt="%.3f",
        padding=4,
    )

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR / "unseen_scenario_performance.png",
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

    timeslot_records = load_json(TIMESLOT_PATH)
    unseen_records = load_json(UNSEEN_PATH)

    print("\n========== SUPPLEMENTAL NLU EVALUATION ==========")

    print(f"Time-slot records: {len(timeslot_records)}")

    print(f"Conversational records: {len(unseen_records)}")

    # Time-slot evaluation.

    timeslot_results = evaluate_timeslots(timeslot_records)

    timeslot_metrics = calculate_timeslot_metrics(timeslot_results)

    status_metrics = calculate_status_metrics(timeslot_results)

    timeslot_results.to_csv(
        RESULTS_DIR / "timeslot_predictions.csv",
        index=False,
    )

    status_metrics.to_csv(
        RESULTS_DIR / "timeslot_status_metrics.csv",
        index=False,
    )

    save_json(
        timeslot_metrics,
        RESULTS_DIR / "timeslot_metrics.json",
    )

    # Additional conversational scenarios.

    pipeline = NLUPipeline()

    unseen_results = evaluate_edge_cases(
        pipeline,
        unseen_records,
    )

    unseen_results.to_csv(
        RESULTS_DIR / "unseen_scenario_results.csv",
        index=False,
    )

    unseen_metrics = calculate_intent_metrics(
        unseen_results["expected_intent"],
        unseen_results["predicted_intent"],
    )

    unseen_summary = {
        "records": len(unseen_results),
        "intent_metrics": unseen_metrics,
        "entity_exact_match_accuracy": float(unseen_results["entities_correct"].mean()),
        "issue_accuracy": float(unseen_results["issues_correct"].mean()),
        "passed": int(unseen_results["passed"].sum()),
        "pass_rate": float(unseen_results["passed"].mean()),
    }

    save_json(
        unseen_summary,
        RESULTS_DIR / "unseen_scenario_metrics.json",
    )

    # Save failures for transparent error analysis.

    timeslot_results[~timeslot_results["passed"]].to_csv(
        RESULTS_DIR / "timeslot_failures.csv",
        index=False,
    )

    unseen_results[~unseen_results["passed"]].to_csv(
        RESULTS_DIR / "unseen_scenario_failures.csv",
        index=False,
    )

    summary = {
        "timeslot_dataset_sha256": file_sha256(TIMESLOT_PATH),
        "unseen_dataset_sha256": file_sha256(UNSEEN_PATH),
        "timeslot_evaluation": timeslot_metrics,
        "conversational_evaluation": unseen_summary,
    }

    save_json(
        summary,
        RESULTS_DIR / "supplemental_summary.json",
    )

    # Generate visual reports.

    plot_timeslot_metrics(timeslot_metrics)
    plot_status_performance(status_metrics)
    plot_unseen_performance(unseen_results)

    print("\n========== TIME-SLOT METRICS ==========")

    print(
        json.dumps(
            timeslot_metrics,
            indent=2,
        )
    )

    print("\n========== VALIDATION STATUS ANALYSIS ==========")

    print(status_metrics.to_string(index=False))

    print("\n========== CONVERSATIONAL METRICS ==========")

    print(
        json.dumps(
            unseen_summary,
            indent=2,
        )
    )

    print("\n========== FAILED TIME-SLOT SCENARIOS ==========")

    print(
        timeslot_results[~timeslot_results["passed"]][
            [
                "id",
                "text",
                "expected_status",
                "predicted_status",
                "expected_slot",
                "predicted_slot",
            ]
        ].to_string(index=False)
    )

    print("\n========== FAILED CONVERSATIONAL SCENARIOS ==========")

    print(
        unseen_results[~unseen_results["passed"]][
            [
                "id",
                "text",
                "expected_intent",
                "predicted_intent",
                "entities_correct",
                "issues_correct",
            ]
        ].to_string(index=False)
    )

    print(f"\nReports saved to: {RESULTS_DIR}")

    print("\nSUPPLEMENTAL EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
