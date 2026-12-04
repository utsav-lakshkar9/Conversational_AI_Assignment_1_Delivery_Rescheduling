import pandas as pd
import pytest

from evaluation.nlu_evaluation import (
    calculate_entity_metrics,
    calculate_intent_metrics,
    calculate_latency_metrics,
    complete_entities,
    normalize_gold_entities,
    safe_divide,
)


def test_complete_entities():

    result = complete_entities({"tracking_id": "TRK1001"})

    assert result == {
        "tracking_id": "TRK1001",
        "delivery_date": None,
        "time_slot": None,
    }


def test_empty_entities():

    result = complete_entities({})

    assert all(value is None for value in result.values())


def test_gold_entity_normalization():

    entities, issues = normalize_gold_entities(
        {
            "tracking_id": "trk1001",
            "delivery_date": "tomorrow",
            "time_slot": "afternoon",
        }
    )

    assert entities == {
        "tracking_id": "TRK1001",
        "delivery_date": "2026-12-05",
        "time_slot": "14:00-16:00",
    }

    assert issues == {}


def test_gold_ambiguous_date():

    entities, issues = normalize_gold_entities({"delivery_date": "next week"})

    assert entities["delivery_date"] is None

    assert issues == {"delivery_date": "ambiguous"}


def test_gold_past_date():

    entities, issues = normalize_gold_entities({"delivery_date": "yesterday"})

    assert entities["delivery_date"] is None

    assert issues == {"delivery_date": "past_date"}


def test_gold_unmapped_date():

    with pytest.raises(ValueError):

        normalize_gold_entities({"delivery_date": "some unknown expression"})


def test_gold_unmapped_slot():

    with pytest.raises(ValueError):

        normalize_gold_entities({"time_slot": "unknown slot"})


def test_safe_divide():

    assert safe_divide(4, 2) == 2.0


def test_safe_divide_zero():

    assert safe_divide(0, 0) == 0.0


def test_perfect_intent_accuracy():

    labels = [
        "track_shipment",
        "check_delay",
        "confirm",
    ]

    result = calculate_intent_metrics(
        labels,
        labels,
    )

    assert result["accuracy"] == 1.0
    assert result["weighted_f1"] == 1.0


def test_incorrect_intent_accuracy():

    expected = [
        "track_shipment",
        "check_delay",
    ]

    predicted = [
        "cancel",
        "confirm",
    ]

    result = calculate_intent_metrics(
        expected,
        predicted,
    )

    assert result["accuracy"] == 0.0


def test_entity_metrics():

    frame = pd.DataFrame(
        {
            "expected_tracking_id": [
                "TRK1001",
                "TRK1002",
                None,
            ],
            "predicted_tracking_id": [
                "TRK1001",
                "TRK9999",
                "TRK1003",
            ],
            "expected_delivery_date": [
                None,
                None,
                None,
            ],
            "predicted_delivery_date": [
                None,
                None,
                None,
            ],
            "expected_time_slot": [
                None,
                None,
                None,
            ],
            "predicted_time_slot": [
                None,
                None,
                None,
            ],
        }
    )

    result = calculate_entity_metrics(frame)

    tracking = result[result["entity"] == "tracking_id"].iloc[0]

    assert tracking["true_positives"] == 1
    assert tracking["false_positives"] == 2
    assert tracking["false_negatives"] == 1

    assert tracking["precision"] == pytest.approx(1 / 3)

    assert tracking["recall"] == pytest.approx(1 / 2)

    assert tracking["f1"] == pytest.approx(0.4)


def test_latency_metrics():

    frame = pd.DataFrame(
        {
            "latency_ms": [
                10.0,
                20.0,
                30.0,
            ]
        }
    )

    result = calculate_latency_metrics(frame)

    assert result["samples"] == 3
    assert result["mean"] == 20.0
    assert result["median"] == 20.0
    assert result["minimum"] == 10.0
    assert result["maximum"] == 30.0
    assert result["p95"] == pytest.approx(29.0)
