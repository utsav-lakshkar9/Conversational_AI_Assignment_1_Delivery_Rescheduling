from datetime import date, datetime
from unittest.mock import Mock

import pytest

import nlu.nlu_pipeline as pipeline_module
from nlu.date_parser import (
    get_reference_date,
    normalize_date,
    parse_date_from_text,
)
from nlu.entity_extractor import (
    EntityExtractor,
    extract_time_slot,
    extract_tracking_id,
    normalize_time_token,
)
from nlu.preprocessing import (
    normalize_text,
    preprocess_for_entities,
    preprocess_for_intent,
)


class MockIntentClassifier:

    def predict(self, text):

        return {
            "intent": "unknown",
            "confidence": 0.25,
        }


@pytest.mark.parametrize(
    "text, expected",
    [
        ("“Hello”", '"Hello"'),
        ("‘Track’", "'Track'"),
        ("10:00—12:00", "10:00-12:00"),
        ("ＴＲＫ１００１", "TRK1001"),
        ("Track\tmy\nparcel", "Track my parcel"),
        ("   ", ""),
    ],
)
def test_additional_normalization(text, expected):

    assert normalize_text(text) == expected


@pytest.mark.parametrize(
    "text",
    [None, 123, [], {}],
)
def test_invalid_input_types(text):

    with pytest.raises(TypeError):

        normalize_text(text)


def test_intent_masking_preserves_invalid_id():

    assert preprocess_for_intent("Track TRK123") == "track trk123"


def test_entity_preprocessing_preserves_case():

    assert preprocess_for_entities("  TRK1001  ") == "TRK1001"


@pytest.mark.parametrize(
    "reference",
    [
        "2026-12-04",
        date(2026, 12, 4),
        datetime(2026, 12, 4, 12, 0),
    ],
)
def test_reference_date_types(reference):

    assert get_reference_date(reference) == (date(2026, 12, 4))


def test_default_reference_date():

    assert isinstance(
        get_reference_date(),
        date,
    )


def test_invalid_reference_date_type():

    with pytest.raises(TypeError):

        get_reference_date(123)


def test_invalid_reference_date_string():

    with pytest.raises(ValueError):

        get_reference_date("invalid-date")


@pytest.mark.parametrize(
    "expression",
    [None, "", "next week", "next month"],
)
def test_unresolved_date(expression):

    assert (
        normalize_date(
            expression,
            reference_date="2026-12-04",
        )
        is None
    )


def test_past_date_validation():

    result = parse_date_from_text(
        "Deliver yesterday",
        reference_date="2026-12-04",
    )

    assert result["status"] == "past_date"


def test_duplicate_tracking_id():

    result = extract_tracking_id("TRK1001 or TRK1001")

    assert result["status"] == "valid"
    assert result["value"] == "TRK1001"


def test_tracking_id_missing():

    result = extract_tracking_id("Where is my parcel?")

    assert result["status"] == "missing"
    assert result["value"] is None


@pytest.mark.parametrize(
    "text, expected",
    [
        ("12 AM", "00:00"),
        ("12 PM", "12:00"),
        ("2 PM", "14:00"),
        ("10 AM", "10:00"),
        ("23:59", "23:59"),
        ("25:00", None),
        ("10:75", None),
        ("13 PM", None),
    ],
)
def test_time_token_boundaries(text, expected):

    assert normalize_time_token(text) == expected


def test_repeated_identical_time_slot():

    result = extract_time_slot("Morning, preferably morning")

    assert result["status"] == "valid"
    assert result["value"] == "10:00-12:00"


def test_injected_pipeline_dependencies():

    classifier = MockIntentClassifier()
    extractor = EntityExtractor()

    pipeline = pipeline_module.NLUPipeline(
        classifier=classifier,
        extractor=extractor,
    )

    assert pipeline.classifier is classifier
    assert pipeline.extractor is extractor


def test_ml_fallback_diagnostics():

    pipeline = pipeline_module.NLUPipeline(classifier=MockIntentClassifier())

    result = pipeline.parse(
        "Something interesting",
        reference_date="2026-12-04",
    )

    assert result["intent"] == "unknown"
    assert result["intent_source"] == "ml"
    assert result["confidence"] == 0.25


def test_pipeline_cache(monkeypatch):

    pipeline_module.get_pipeline.cache_clear()

    fake_pipeline = Mock()

    constructor = Mock(return_value=fake_pipeline)

    monkeypatch.setattr(
        pipeline_module,
        "NLUPipeline",
        constructor,
    )

    try:

        first = pipeline_module.get_pipeline()
        second = pipeline_module.get_pipeline()

        assert first is second
        assert first is fake_pipeline

        constructor.assert_called_once_with()

    finally:

        pipeline_module.get_pipeline.cache_clear()


def test_public_parse_message_delegation(
    monkeypatch,
):

    fake_pipeline = Mock()

    fake_pipeline.parse.return_value = {"intent": "greeting"}

    monkeypatch.setattr(
        pipeline_module,
        "get_pipeline",
        lambda: fake_pipeline,
    )

    result = pipeline_module.parse_message(
        "Hello",
        reference_date="2026-12-04",
    )

    assert result["intent"] == "greeting"

    fake_pipeline.parse.assert_called_once_with(
        "Hello",
        reference_date="2026-12-04",
    )
