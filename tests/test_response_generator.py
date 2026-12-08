"""Tests for the response generator."""

import pytest

from dialogue.dialogue_manager import ACTIONS, DialogueManager
from mocks.mock_backend import MockBackend
from response import generate_response
from response.generator import TEMPLATES, fmt_date, fmt_slot

REFERENCE = "2026-12-08"

# Conversations that together produce almost every dialogue action.
CONVERSATIONS = [
    [
        "hi",
        "Why is my parcel TRK1001 delayed?",
        "yes",
        "Friday afternoon",
        "evening",
        "confirm",
        "bye",
    ],
    [
        "I want to reschedule my delivery",
        "TRK1002",
        "Saturday",
        "morning",
        "make it Monday instead",
        "confirm",
    ],
    ["Track TRK1003", "reschedule it to Saturday morning"],
    ["Track TRK9999", "Reschedule TRK123", "Track TRK1001 and TRK1002", "TRK1500"],
    [
        "Reschedule TRK1001 to yesterday",
        "deliver it 3 to 5",
        "Saturday 12:00 to 13:00",
        "30 December",
        "Sunday",
    ],
    [
        "Reschedule TRK1002 to Saturday morning",
        "what's the weather today?",
        "cancel",
        "confirm",
        "bye",
    ],
    ["", "start over", "actually", "blah blah"],
    ["Reschedule TRK1002 to Thursday afternoon"],
]


def all_turns():
    for conversation in CONVERSATIONS:
        dm = DialogueManager(MockBackend(REFERENCE), reference_date=REFERENCE)
        for text in conversation:
            result = dm.handle(text)
            yield text, result["action"], result["payload"]


def test_every_dialogue_action_has_a_template():
    assert set(TEMPLATES) == ACTIONS


def test_real_payloads_render_without_errors():
    for text, action, payload in all_turns():
        reply = generate_response(action, payload)
        assert isinstance(reply, str) and reply.strip(), (text, action)
        assert "{" not in reply and "None" not in reply, (text, action, reply)


def test_formatting_helpers():
    assert fmt_date("2026-12-12") == "Saturday 12 Dec 2026"
    assert fmt_slot("14:00-16:00") == "afternoon (14:00-16:00)"
    assert fmt_slot("12:00-13:00") == "12:00-13:00"


def test_success_reply_states_only_backend_facts():
    reply = generate_response(
        "reschedule_success",
        {
            "summary": {
                "tracking_id": "TRK1002",
                "confirmation_id": "RSC10001",
                "status": "rescheduled",
                "delivery_date": "2026-12-12",
                "time_slot": "10:00-12:00",
                "previous_date": "2026-12-10",
                "previous_time_slot": "14:00-16:00",
            }
        },
    )

    assert "RSC10001" in reply
    assert "Saturday 12 Dec 2026" in reply
    assert "Thursday 10 Dec 2026" in reply


def test_confirmation_prompt_asks_for_explicit_confirm():
    reply = generate_response(
        "request_confirmation",
        {
            "tracking_id": "TRK1002",
            "delivery_date": "2026-12-12",
            "time_slot": "10:00-12:00",
            "current_date": "2026-12-10",
            "current_time_slot": "14:00-16:00",
        },
    )

    assert "confirm" in reply and "cancel" in reply


@pytest.mark.parametrize(
    "action, payload",
    [
        (
            "service_error",
            {"operation": "reschedule", "retry": True, "changes_made": False},
        ),
        (
            "reschedule_cancelled",
            {
                "tracking_id": "TRK1002",
                "current_date": "2026-12-10",
                "current_time_slot": "14:00-16:00",
            },
        ),
    ],
)
def test_failure_and_cancel_replies_say_nothing_changed(action, payload):
    reply = generate_response(action, payload).lower()

    assert "no changes" in reply or "not changed" in reply


def test_unknown_action_has_safe_fallback():
    assert "went wrong" in generate_response("no_such_action", {})
