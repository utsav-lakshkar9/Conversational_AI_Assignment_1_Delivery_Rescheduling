import pytest

from nlu.nlu_pipeline import NLUPipeline

REFERENCE_DATE = "2026-12-04"


class MockConfirmClassifier:
    """Simulate a classifier that always predicts confirmation."""

    def predict(self, text):

        return {
            "intent": "confirm",
            "confidence": 0.95,
        }


@pytest.fixture
def pipeline():

    return NLUPipeline(classifier=MockConfirmClassifier())


@pytest.mark.parametrize(
    "text",
    [
        "Yes",
        "Yes, please confirm",
        "Go ahead",
        "Proceed",
        "Book it",
        "That works",
        "I approve",
        "Lock in the slot",
    ],
)
def test_explicit_confirmation_allowed(pipeline, text):

    result = pipeline.parse(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "confirm"
    assert result["intent_source"] == "rule"


@pytest.mark.parametrize(
    "text",
    [
        "I might confirm later",
        "What happens if I confirm?",
        "I am not sure",
        "Maybe",
        "Let me think about it",
        "I have not confirmed anything",
        "Do not confirm yet",
        "Can I confirm tomorrow?",
        "I will decide later",
        "Yes, but I am not sure",
    ],
)
def test_ml_only_confirmation_blocked(pipeline, text):

    result = pipeline.parse(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "unknown"
    assert result["ml_intent"] == "confirm"
    assert result["intent_source"] == "rule"
    assert result["confidence"] is None


@pytest.mark.parametrize(
    "text",
    [
        "No",
        "Cancel",
        "Please don't proceed",
        "Keep the original delivery",
        "I decline",
    ],
)
def test_cancellation_overrides_ml(pipeline, text):

    result = pipeline.parse(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "cancel"


@pytest.mark.parametrize(
    "text",
    [
        "Yes, but make it Monday",
        "Actually make it Tuesday",
        "I meant Friday",
        "Change that to tomorrow",
    ],
)
def test_correction_overrides_ml(pipeline, text):

    result = pipeline.parse(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "correct_details"


def test_original_ml_prediction_preserved(pipeline):

    result = pipeline.parse(
        "Maybe later",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "unknown"
    assert result["ml_intent"] == "confirm"
    assert result["ml_confidence"] == 0.95


def test_public_interface_preserved(pipeline):

    result = pipeline.parse(
        "Yes",
        reference_date=REFERENCE_DATE,
    )

    assert set(result) == {
        "intent",
        "entities",
        "confidence",
        "intent_source",
        "ml_intent",
        "ml_confidence",
        "entity_details",
        "entity_issues",
    }
