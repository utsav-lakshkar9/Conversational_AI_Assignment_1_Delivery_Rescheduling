"""End-to-end tests: NLU -> dialogue manager -> DeliveryService -> responses.

These are the five use cases (UC1-UC5) and the negative/edge scenarios
reported in the test table, run through the real application code.
Reference date 2026-12-08: Friday = 11 Dec (afternoon full),
Saturday = 12 Dec, Sunday = 13 Dec (no slots), Monday = 14 Dec.
"""

import app


def run(messages):
    """Run one conversation; return (manager, list of (action, reply))."""

    manager = app.build_assistant("2026-12-08")
    turns = []
    for text in messages:
        result = manager.handle(text)
        reply = app.generate_response(result["action"], result["payload"])
        turns.append((result["action"], reply))
    return manager, turns


# ---------------------------------------------------------------------------
# Use cases
# ---------------------------------------------------------------------------


def test_uc1_track_and_explain_delay():
    _, turns = run(["Why is my parcel TRK1001 delayed?"])
    action, reply = turns[0]

    assert action == "explain_delay"
    assert "Heavy rain" in reply
    assert "reschedule" in reply.lower()


def test_uc2_multi_turn_slot_filling_and_confirmed_write():
    manager, turns = run(
        [
            "I want to reschedule my delivery",
            "TRK1002",
            "Saturday",
            "morning",
            "confirm",
        ]
    )

    assert [a for a, _ in turns] == [
        "ask_tracking_id",
        "ask_date",
        "ask_time_slot",
        "request_confirmation",
        "reschedule_success",
    ]
    assert "RSC10001" in turns[-1][1]
    assert manager.backend.shipments["TRK1002"]["delivery_date"] == "2026-12-12"


def test_uc3_several_details_in_one_message():
    _, turns = run(["Reschedule TRK1002 to Saturday morning", "confirm"])

    assert turns[0][0] == "request_confirmation"
    assert "Saturday 12 Dec 2026" in turns[0][1]
    assert turns[1][0] == "reschedule_success"


def test_uc4_correction_rechecks_and_writes_only_the_new_date():
    manager, turns = run(
        ["Reschedule TRK1002 to Saturday morning", "make it Monday instead", "confirm"]
    )

    assert turns[1][0] == "request_confirmation"
    assert "Monday 14 Dec 2026" in turns[1][1]
    assert turns[2][0] == "reschedule_success"
    assert manager.backend.capacity["2026-12-12"]["10:00-12:00"] == 3
    assert manager.backend.capacity["2026-12-14"]["10:00-12:00"] == 2


def test_uc5_full_slot_alternatives_then_date_change():
    _, turns = run(
        [
            "Reschedule TRK1001 to Friday afternoon",
            "Actually make it Saturday",
            "confirm",
        ]
    )

    assert turns[0][0] == "slot_unavailable"
    assert "fully booked" in turns[0][1]
    assert turns[1][0] == "request_confirmation"
    assert "afternoon (14:00-16:00)" in turns[1][1]
    assert turns[2][0] == "reschedule_success"


# ---------------------------------------------------------------------------
# Negative and edge scenarios
# ---------------------------------------------------------------------------


def test_unknown_tracking_id():
    _, turns = run(["Track TRK9999"])

    assert turns[0][0] == "shipment_not_found"
    assert "TRK9999" in turns[0][1]


def test_delivered_shipment_cannot_be_rescheduled():
    manager, turns = run(["Reschedule TRK1003 to Saturday morning", "confirm"])

    assert turns[0][0] == "not_reschedulable"
    assert turns[1][0] == "nothing_to_confirm"
    assert manager.backend.reschedules == []


def test_past_date_is_rejected():
    _, turns = run(["Reschedule TRK1001 to yesterday"])

    assert turns[0][0] == "past_date"


def test_out_of_scope_keeps_the_pending_request():
    manager, turns = run(
        [
            "Reschedule TRK1002 to Saturday morning",
            "what's the weather today?",
            "confirm",
        ]
    )

    assert turns[1][0] == "out_of_scope"
    assert turns[2][0] == "reschedule_success"
    assert manager.backend.shipments["TRK1002"]["delivery_date"] == "2026-12-12"


def test_backend_outage_reports_no_change():
    _, turns = run(["Track TRK1500"])

    assert turns[0][0] == "service_error"
    assert "No changes were made" in turns[0][1]


def test_cancel_makes_no_change():
    manager, turns = run(["Reschedule TRK1002 to Saturday morning", "cancel"])

    assert turns[1][0] == "reschedule_cancelled"
    assert manager.backend.reschedules == []


def test_chat_helper_returns_text():
    manager = app.build_assistant()

    assert "tracking ID" in app.chat(manager, "I want to reschedule my delivery")
