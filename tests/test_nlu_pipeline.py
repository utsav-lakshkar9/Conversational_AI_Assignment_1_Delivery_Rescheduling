import pytest

from nlu.nlu_pipeline import NLUPipeline, parse_message

REFERENCE_DATE = "2026-12-04"


class MockClassifier:

    def predict(self, text):

        return {
            "intent": "unknown",
            "confidence": 0.25,
        }


@pytest.fixture
def pipeline():

    return NLUPipeline(classifier=MockClassifier())


def test_output_schema(pipeline):

    result = pipeline.parse(
        "Track TRK1001",
        REFERENCE_DATE,
    )

    expected_keys = {
        "intent",
        "entities",
        "confidence",
        "intent_source",
        "ml_intent",
        "ml_confidence",
        "entity_details",
        "entity_issues",
    }

    assert expected_keys.issubset(result)


def test_tracking_request(pipeline):

    result = pipeline.parse(
        "Track TRK1001",
        REFERENCE_DATE,
    )

    assert result["intent"] == "track_shipment"
    assert result["entities"]["tracking_id"] == "TRK1001"


def test_delay_request(pipeline):

    result = pipeline.parse(
        "Why is TRK1001 delayed?",
        REFERENCE_DATE,
    )

    assert result["intent"] == "check_delay"


def test_multi_entity_request(pipeline):

    result = pipeline.parse(
        "Reschedule TRK1001 to tomorrow afternoon",
        REFERENCE_DATE,
    )

    assert result["intent"] == "reschedule_delivery"

    assert result["entities"] == {
        "tracking_id": "TRK1001",
        "delivery_date": "2026-12-05",
        "time_slot": "14:00-16:00",
    }


def test_correction(pipeline):

    result = pipeline.parse(
        "Actually make it Monday morning",
        REFERENCE_DATE,
    )

    assert result["intent"] == "correct_details"

    assert result["entities"]["delivery_date"] == "2026-12-07"


def test_confirmation(pipeline):

    result = pipeline.parse(
        "Yes, confirm",
        REFERENCE_DATE,
    )

    assert result["intent"] == "confirm"


def test_cancellation(pipeline):

    result = pipeline.parse(
        "Cancel my request",
        REFERENCE_DATE,
    )

    assert result["intent"] == "cancel"


def test_invalid_tracking_id(pipeline):

    result = pipeline.parse(
        "Track TRK123",
        REFERENCE_DATE,
    )

    assert result["entities"]["tracking_id"] is None

    assert result["entity_issues"]["tracking_id"] == "invalid"


def test_ambiguous_date(pipeline):

    result = pipeline.parse(
        "Deliver next week",
        REFERENCE_DATE,
    )

    assert result["entity_issues"]["delivery_date"] == "ambiguous"


def test_past_date(pipeline):

    result = pipeline.parse(
        "Deliver yesterday",
        REFERENCE_DATE,
    )

    assert result["entity_issues"]["delivery_date"] == "past_date"


def test_rule_override(pipeline):

    result = pipeline.parse(
        "Track TRK1001",
        REFERENCE_DATE,
    )

    assert result["intent_source"] == "rule"
    assert result["ml_intent"] == "unknown"
    assert result["confidence"] is None


def test_ml_fallback(pipeline):

    result = pipeline.parse(
        "Something interesting",
        REFERENCE_DATE,
    )

    assert result["intent_source"] == "ml"
    assert result["intent"] == "unknown"
    assert result["confidence"] == 0.25


def test_empty_input(pipeline):

    result = pipeline.parse(
        "",
        REFERENCE_DATE,
    )

    assert result["intent"] == "unknown"

    assert all(value is None for value in result["entities"].values())


def test_invalid_input(pipeline):

    with pytest.raises(TypeError):

        pipeline.parse(
            None,
            REFERENCE_DATE,
        )


def test_real_model_integration():

    result = parse_message(
        "Reschedule TRK1001 to tomorrow afternoon",
        REFERENCE_DATE,
    )

    assert result["intent"] == "reschedule_delivery"

    assert result["entities"]["tracking_id"] == "TRK1001"

    assert 0.0 <= result["ml_confidence"] <= 1.0
