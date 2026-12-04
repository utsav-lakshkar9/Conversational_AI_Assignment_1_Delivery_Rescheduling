import pytest

from nlu.date_parser import parse_date_from_text
from nlu.entity_extractor import extract_time_slot
from nlu.intent_rules import detect_rule_intent
from nlu.nlu_pipeline import NLUPipeline

REFERENCE_DATE = "2026-12-04"


@pytest.fixture(scope="module")
def pipeline():
    return NLUPipeline()


# Original failed edge cases.


def test_indirect_tracking_request(pipeline):

    result = pipeline.parse(
        "Could you tell me where my package TRK1021 is right now?",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "track_shipment"
    assert result["entities"]["tracking_id"] == "TRK1021"


def test_negated_arrival_delay(pipeline):

    result = pipeline.parse(
        "Why has my shipment TRK1034 still not arrived?",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "check_delay"
    assert result["entities"]["tracking_id"] == "TRK1034"


def test_between_and_time_range(pipeline):

    result = pipeline.parse(
        "Could you reschedule TRK1042 for tomorrow " "between 2 PM and 4 PM?",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "reschedule_delivery"

    assert result["entities"] == {
        "tracking_id": "TRK1042",
        "delivery_date": "2026-12-05",
        "time_slot": "14:00-16:00",
    }

    assert result["entity_issues"] == {}


def test_standalone_time_slot(pipeline):

    result = pipeline.parse(
        "14:00-16:00",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "provide_details"
    assert result["entities"]["delivery_date"] is None
    assert result["entities"]["time_slot"] == "14:00-16:00"
    assert result["entity_issues"] == {}


def test_greeting_without_time_slot(pipeline):

    result = pipeline.parse(
        "Good morning",
        reference_date=REFERENCE_DATE,
    )

    assert result["intent"] == "greeting"

    assert result["entities"] == {
        "tracking_id": None,
        "delivery_date": None,
        "time_slot": None,
    }


# Date and time separation.


@pytest.mark.parametrize(
    "text",
    [
        "14:00-16:00",
        "10:00-12:00",
        "16:00-18:00",
        "2 PM to 4 PM",
        "Between 10 AM and 12 PM",
        "10-12",
    ],
)
def test_time_expression_not_date(text):

    result = parse_date_from_text(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["delivery_date"] is None
    assert result["status"] == "missing"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("25/12/2026", "2026-12-25"),
        ("25-12-2026", "2026-12-25"),
        ("2026-12-25", "2026-12-25"),
        ("25/12", "2026-12-25"),
    ],
)
def test_numeric_dates_preserved(text, expected):

    result = parse_date_from_text(
        text,
        reference_date=REFERENCE_DATE,
    )

    assert result["delivery_date"] == expected
    assert result["status"] == "valid"


def test_date_and_explicit_time_range(pipeline):

    result = pipeline.parse(
        "Reschedule TRK1001 to 25/12/2026 " "between 10 AM and 12 PM",
        reference_date=REFERENCE_DATE,
    )

    assert result["entities"] == {
        "tracking_id": "TRK1001",
        "delivery_date": "2026-12-25",
        "time_slot": "10:00-12:00",
    }


# Time range normalization.


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Between 10 AM and 12 PM", "10:00-12:00"),
        ("Between 2 PM and 4 PM", "14:00-16:00"),
        ("Between 4 PM and 6 PM", "16:00-18:00"),
        ("14:00-16:00", "14:00-16:00"),
        ("2 PM to 4 PM", "14:00-16:00"),
        ("10 AM until 12 PM", "10:00-12:00"),
        ("Morning", "10:00-12:00"),
        ("Afternoon", "14:00-16:00"),
        ("Evening", "16:00-18:00"),
    ],
)
def test_supported_time_ranges(text, expected):

    result = extract_time_slot(text)

    assert result["value"] == expected
    assert result["status"] == "valid"


@pytest.mark.parametrize(
    "text",
    [
        "Good morning",
        "Good afternoon!",
        "Good evening.",
    ],
)
def test_greetings_not_delivery_slots(text):

    result = extract_time_slot(text)

    assert result["value"] is None
    assert result["status"] == "missing"


def test_invalid_between_range():

    result = extract_time_slot("Between 4 PM and 2 PM")

    assert result["value"] is None
    assert result["status"] == "invalid"


def test_ambiguous_named_slots():

    result = extract_time_slot("Morning or evening")

    assert result["value"] is None
    assert result["status"] == "ambiguous"


def test_bare_time_range():

    result = extract_time_slot("10-12")

    assert result["value"] is None
    assert result["status"] == "ambiguous"


def test_conjunction_not_confirmed_range():

    result = extract_time_slot("2 PM and 4 PM")

    assert result["value"] is None


# Intent rule precedence.


def test_correction_with_negation():

    assert (
        detect_rule_intent("I meant TRK1048, not the previous tracking number")
        == "correct_details"
    )


def test_confirmation_with_correction():

    assert detect_rule_intent("Yes, but make it Monday instead") == "correct_details"


def test_explicit_rejection():

    assert detect_rule_intent("Please don't proceed") == "cancel"


def test_explicit_confirmation():

    assert detect_rule_intent("Yes, please confirm") == "confirm"


def test_negated_rescheduling_not_forced():

    assert detect_rule_intent("I do not want to reschedule my delivery") is None
