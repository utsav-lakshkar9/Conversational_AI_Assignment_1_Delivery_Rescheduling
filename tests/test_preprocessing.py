import pytest

from nlu.preprocessing import (
    normalize_text,
    preprocess_for_entities,
    preprocess_for_intent,
)


def test_whitespace_normalization():
    assert normalize_text("  Hello   there  ") == "Hello there"


def test_tracking_id_masking():
    assert preprocess_for_intent("Track TRK1001") == "track tracking_id"


def test_lowercase_tracking_id():
    assert preprocess_for_intent("Track trk1002") == "track tracking_id"


def test_multiple_tracking_ids():
    assert preprocess_for_intent("TRK1001 and TRK1002") == "tracking_id and tracking_id"


def test_entity_preservation():
    assert preprocess_for_entities("Track TRK1001") == "Track TRK1001"


def test_negation_preservation():
    assert preprocess_for_intent("Don't reschedule") == "don't reschedule"


def test_unicode_apostrophe():
    assert normalize_text("Don’t cancel") == "Don't cancel"


def test_time_slot_preservation():
    assert preprocess_for_entities("2 PM – 4 PM") == "2 PM - 4 PM"


def test_relative_date_preservation():
    assert preprocess_for_entities("Deliver tomorrow") == "Deliver tomorrow"


def test_empty_input():
    assert normalize_text("") == ""


def test_invalid_input():
    with pytest.raises(TypeError):
        normalize_text(None)
