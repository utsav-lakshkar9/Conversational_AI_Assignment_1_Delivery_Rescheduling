import pytest

from nlu.intent_rules import detect_rule_intent


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello", "greeting"),
        ("Hi there", "greeting"),
        ("Track TRK1001", "track_shipment"),
        ("Where is my parcel?", "track_shipment"),
        ("Why is TRK1001 delayed?", "check_delay"),
        ("Explain the delay", "check_delay"),
        ("Reschedule TRK1001", "reschedule_delivery"),
        ("Postpone my delivery", "reschedule_delivery"),
        ("Actually make it Monday", "correct_details"),
        ("Correction: TRK1002", "correct_details"),
        ("My tracking ID is TRK1001", "provide_details"),
        ("TRK1001", "provide_details"),
        ("Yes", "confirm"),
        ("Yes, confirm", "confirm"),
        ("Go ahead", "confirm"),
        ("Cancel", "cancel"),
        ("Do not proceed", "cancel"),
        ("Cancel my request", "cancel"),
        ("", "unknown"),
    ],
)
def test_explicit_intent_rules(text, expected):

    assert detect_rule_intent(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Tell me a joke",
        "Something interesting",
        "Don't reschedule my delivery",
    ],
)
def test_no_unsafe_rule_override(text):

    assert detect_rule_intent(text) is None


def test_mixed_confirmation_and_correction():

    assert detect_rule_intent("Yes, but make it Monday") == "correct_details"


def test_standalone_date():

    details = {
        "delivery_date": {
            "raw_value": "tomorrow",
            "value": "2026-12-05",
            "status": "valid",
        }
    }

    assert detect_rule_intent("tomorrow", details) == "provide_details"


def test_standalone_time_slot():

    details = {
        "time_slot": {
            "raw_value": "afternoon",
            "value": "14:00-16:00",
            "status": "valid",
        }
    }

    assert detect_rule_intent("afternoon", details) == "provide_details"
