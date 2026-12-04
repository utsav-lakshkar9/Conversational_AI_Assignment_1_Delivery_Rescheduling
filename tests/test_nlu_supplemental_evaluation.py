import json

import pandas as pd
import pytest

import evaluation.nlu_supplemental_evaluation as se


@pytest.fixture
def timeslot_records():

    return [
        {
            "id": "QA001",
            "text": "Morning",
            "expected_slot": "10:00-12:00",
            "expected_status": "valid",
        },
        {
            "id": "QA002",
            "text": "Morning or evening",
            "expected_slot": None,
            "expected_status": "ambiguous",
        },
        {
            "id": "QA003",
            "text": "16:00-14:00",
            "expected_slot": None,
            "expected_status": "invalid",
        },
        {
            "id": "QA004",
            "text": "Hello",
            "expected_slot": None,
            "expected_status": "missing",
        },
    ]


def test_evaluate_timeslots(timeslot_records):

    results = se.evaluate_timeslots(timeslot_records)

    assert len(results) == 4
    assert results["passed"].all()

    assert results["value_correct"].all()
    assert results["status_correct"].all()


def test_perfect_timeslot_metrics(
    timeslot_records,
):

    results = se.evaluate_timeslots(timeslot_records)

    metrics = se.calculate_timeslot_metrics(results)

    assert metrics["true_positives"] == 1
    assert metrics["false_positives"] == 0
    assert metrics["false_negatives"] == 0

    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0

    assert metrics["pass_rate"] == 1.0


def test_incorrect_timeslot_metrics():

    results = pd.DataFrame(
        {
            "expected_slot": [
                "10:00-12:00",
                "14:00-16:00",
                None,
                None,
            ],
            "predicted_slot": [
                "10:00-12:00",
                "16:00-18:00",
                "10:00-12:00",
                None,
            ],
            "value_correct": [
                True,
                False,
                False,
                True,
            ],
            "status_correct": [
                True,
                True,
                False,
                True,
            ],
            "passed": [
                True,
                False,
                False,
                True,
            ],
        }
    )

    metrics = se.calculate_timeslot_metrics(results)

    assert metrics["true_positives"] == 1
    assert metrics["false_positives"] == 2
    assert metrics["false_negatives"] == 1

    assert metrics["precision"] == (pytest.approx(1 / 3))

    assert metrics["recall"] == (pytest.approx(0.5))

    assert metrics["f1"] == (pytest.approx(0.4))

    assert metrics["pass_rate"] == 0.5


def test_no_positive_timeslots():

    results = pd.DataFrame(
        {
            "expected_slot": [None],
            "predicted_slot": [None],
            "value_correct": [True],
            "status_correct": [True],
            "passed": [True],
        }
    )

    metrics = se.calculate_timeslot_metrics(results)

    assert metrics["support"] == 0
    assert metrics["precision"] == 0.0
    assert metrics["recall"] == 0.0
    assert metrics["f1"] == 0.0

    assert metrics["pass_rate"] == 1.0


def test_status_metrics(timeslot_records):

    results = se.evaluate_timeslots(timeslot_records)

    metrics = se.calculate_status_metrics(results)

    assert len(metrics) == 4

    assert set(metrics["status"]) == {
        "valid",
        "ambiguous",
        "invalid",
        "missing",
    }

    assert metrics["passed"].sum() == 4


def test_status_without_support():

    results = pd.DataFrame(
        {
            "expected_status": ["valid"],
            "passed": [True],
        }
    )

    metrics = se.calculate_status_metrics(results)

    missing = metrics[metrics["status"] == "missing"].iloc[0]

    assert missing["records"] == 0
    assert missing["passed"] == 0
    assert pd.isna(missing["pass_rate"])


def test_timeslot_plot(
    tmp_path,
    monkeypatch,
    timeslot_records,
):

    monkeypatch.setattr(
        se,
        "PLOTS_DIR",
        tmp_path,
    )

    results = se.evaluate_timeslots(timeslot_records)

    metrics = se.calculate_timeslot_metrics(results)

    se.plot_timeslot_metrics(metrics)

    assert (tmp_path / "timeslot_performance.png").stat().st_size > 0


def test_status_plot(
    tmp_path,
    monkeypatch,
    timeslot_records,
):

    monkeypatch.setattr(
        se,
        "PLOTS_DIR",
        tmp_path,
    )

    results = se.evaluate_timeslots(timeslot_records)

    metrics = se.calculate_status_metrics(results)

    se.plot_status_performance(metrics)

    assert (tmp_path / "timeslot_status_performance.png").stat().st_size > 0


def test_unseen_performance_plot(
    tmp_path,
    monkeypatch,
):

    monkeypatch.setattr(
        se,
        "PLOTS_DIR",
        tmp_path,
    )

    results = pd.DataFrame(
        {
            "intent_correct": [True, False],
            "entities_correct": [True, True],
            "issues_correct": [True, True],
            "passed": [True, False],
        }
    )

    se.plot_unseen_performance(results)

    assert (tmp_path / "unseen_scenario_performance.png").stat().st_size > 0


def test_complete_supplemental_evaluation(
    tmp_path,
    monkeypatch,
    timeslot_records,
):

    results_dir = tmp_path / "reports"
    plots_dir = results_dir / "plots"

    timeslot_path = tmp_path / "timeslots.json"
    unseen_path = tmp_path / "unseen.json"

    timeslot_path.write_text(
        json.dumps(timeslot_records),
        encoding="utf-8",
    )

    unseen_records = [
        {
            "id": "QA_UNSEEN001",
            "category": "greeting",
            "text": "Hello",
            "expected_intent": "greeting",
            "expected_entities": {},
            "expected_issues": {},
        }
    ]

    unseen_path.write_text(
        json.dumps(unseen_records),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        se,
        "TIMESLOT_PATH",
        timeslot_path,
    )

    monkeypatch.setattr(
        se,
        "UNSEEN_PATH",
        unseen_path,
    )

    monkeypatch.setattr(
        se,
        "RESULTS_DIR",
        results_dir,
    )

    monkeypatch.setattr(
        se,
        "PLOTS_DIR",
        plots_dir,
    )

    se.main()

    expected_reports = [
        "supplemental_summary.json",
        "timeslot_metrics.json",
        "timeslot_predictions.csv",
        "timeslot_status_metrics.csv",
        "timeslot_failures.csv",
        "unseen_scenario_metrics.json",
        "unseen_scenario_results.csv",
        "unseen_scenario_failures.csv",
    ]

    for filename in expected_reports:

        assert (results_dir / filename).is_file()

    summary = json.loads(
        (results_dir / "supplemental_summary.json").read_text(encoding="utf-8")
    )

    assert summary["timeslot_evaluation"]["records"] == 4

    assert summary["timeslot_evaluation"]["pass_rate"] == 1.0

    assert summary["conversational_evaluation"]["records"] == 1

    assert summary["conversational_evaluation"]["passed"] == 1

    assert len(list(plots_dir.glob("*.png"))) == 3
