"""Tests for the dialogue manager (Person 2).

The scenario tests run the real NLU pipeline (parse_message) with the
synthetic MockBackend, so they exercise NLU -> dialogue -> backend end to
end. Reference date is fixed at 2026-12-08 (a Tuesday) so weekday
expressions resolve reproducibly:
    Friday 2026-12-11 (14:00-16:00 is full), Saturday 2026-12-12,
    Sunday 2026-12-13 (no slots), Monday 2026-12-14.
"""

import os

import pytest

from dialogue.dialogue_manager import ACTIONS, DialogueManager
from mocks.mock_backend import MockBackend

REFERENCE = "2026-12-08"


@pytest.fixture
def backend():
    # DIALOGUE_BACKEND=service runs the same tests against the real backend
    # (backend/delivery_service.py) instead of the in-memory mock.
    if os.environ.get("DIALOGUE_BACKEND") == "service":
        from backend.delivery_service import DeliveryService

        return DeliveryService()
    return MockBackend(REFERENCE)


@pytest.fixture
def dm(backend):
    return DialogueManager(backend, reference_date=REFERENCE)


def say(dm, *messages):
    """Send messages in order; return the list of actions."""

    return [dm.handle(message) for message in messages]


# ---------------------------------------------------------------------------
# Five use-case scenarios
# ---------------------------------------------------------------------------


def test_uc1_track_and_explain_delay(dm):
    result = dm.handle("Why is my parcel TRK1001 delayed?")

    assert result["action"] == "explain_delay"
    assert result["payload"]["shipment"]["delay_reason"]
    assert result["payload"]["offer_reschedule"] is True
    assert dm.state.awaiting == "reschedule_offer"


def test_uc2_multi_turn_reschedule_with_slot_filling(dm, backend):
    r1, r2, r3, r4, r5 = say(
        dm,
        "I want to reschedule my delivery",
        "TRK1002",
        "Saturday",
        "morning",
        "confirm",
    )

    assert r1["action"] == "ask_tracking_id"
    assert r2["action"] == "ask_date"
    assert "2026-12-12" in r2["payload"]["available_dates"]
    assert r3["action"] == "ask_time_slot"
    assert r3["payload"]["delivery_date"] == "2026-12-12"
    assert r4["action"] == "request_confirmation"
    assert r5["action"] == "reschedule_success"

    summary = r5["payload"]["summary"]
    assert summary["confirmation_id"] == "RSC10001"
    assert summary["delivery_date"] == "2026-12-12"
    assert summary["time_slot"] == "10:00-12:00"
    # The outcome is verifiable in the backend.
    assert backend.shipments["TRK1002"]["delivery_date"] == "2026-12-12"
    assert backend.capacity["2026-12-12"]["10:00-12:00"] == 2


def test_uc3_several_details_in_one_message(dm):
    result = dm.handle("Reschedule TRK1002 to Saturday morning")

    assert result["action"] == "request_confirmation"
    assert result["payload"]["tracking_id"] == "TRK1002"
    assert result["payload"]["delivery_date"] == "2026-12-12"
    assert result["payload"]["time_slot"] == "10:00-12:00"
    assert dm.state.pending_confirmation is True


def test_uc4_correction_after_confirmation_prompt(dm, backend):
    first, corrected, done = say(
        dm,
        "Reschedule TRK1002 to Saturday morning",
        "make it Monday instead",
        "confirm",
    )

    assert first["action"] == "request_confirmation"
    assert corrected["action"] == "request_confirmation"
    assert corrected["payload"]["delivery_date"] == "2026-12-14"
    # Slot is kept from earlier context.
    assert corrected["payload"]["time_slot"] == "10:00-12:00"
    assert done["action"] == "reschedule_success"
    assert done["payload"]["summary"]["delivery_date"] == "2026-12-14"
    # The superseded Saturday request was never written.
    assert backend.capacity["2026-12-12"]["10:00-12:00"] == 3


def test_uc5_full_slot_offers_alternatives_and_rechecks_on_date_change(dm):
    full, changed = say(
        dm,
        "Reschedule TRK1001 to Friday afternoon",
        "Actually make it Saturday",
    )

    assert full["action"] == "slot_unavailable"
    assert full["payload"]["time_slot"] == "14:00-16:00"
    assert "14:00-16:00" not in full["payload"]["available_slots"]
    # The preferred afternoon slot is re-checked on the new date.
    assert changed["action"] == "request_confirmation"
    assert changed["payload"]["delivery_date"] == "2026-12-12"
    assert changed["payload"]["time_slot"] == "14:00-16:00"


# ---------------------------------------------------------------------------
# Negative and edge cases
# ---------------------------------------------------------------------------


def test_unknown_tracking_id_is_not_kept(dm):
    result = dm.handle("Track TRK9999")

    assert result["action"] == "shipment_not_found"
    assert dm.state.tracking_id is None
    assert dm.state.awaiting == "tracking_id"


def test_invalid_tracking_id_format(dm):
    result = dm.handle("Reschedule TRK123")

    assert result["action"] == "invalid_tracking_id"
    assert dm.state.tracking_id is None


def test_two_tracking_ids_are_ambiguous(dm):
    result = dm.handle("Track TRK1001 and TRK1002")

    assert result["action"] == "ambiguous_tracking_id"
    assert result["payload"]["raw_value"] == ["TRK1001", "TRK1002"]


def test_past_date_is_rejected_and_not_stored(dm):
    result = dm.handle("Reschedule TRK1001 to yesterday")

    assert result["action"] == "past_date"
    assert dm.state.delivery_date is None
    assert dm.state.tracking_id == "TRK1001"


def test_ambiguous_time_range_asks_for_clarification(dm):
    say(dm, "Reschedule TRK1001 to Saturday")
    result = dm.handle("deliver it 3 to 5")

    assert result["action"] == "ambiguous_time_slot"
    assert dm.state.delivery_date == "2026-12-12"  # earlier context kept


def test_unsupported_explicit_slot(dm):
    result = dm.handle("Reschedule TRK1001 to Saturday 12:00 to 13:00")

    assert result["action"] == "slot_not_offered"
    assert "10:00-12:00" in result["payload"]["available_slots"]


def test_date_outside_booking_window(dm):
    result = dm.handle("Reschedule TRK1001 to 30 December")

    assert result["action"] == "date_unavailable"
    assert dm.state.delivery_date is None
    assert result["payload"]["available_dates"]


def test_day_without_slots(dm):
    result = dm.handle("Reschedule TRK1001 to Sunday")

    assert result["action"] == "no_slots_on_date"
    assert result["payload"]["date"] == "2026-12-13"


def test_delivered_shipment_cannot_be_rescheduled(dm, backend):
    result = dm.handle("Reschedule TRK1003 to Saturday morning")

    assert result["action"] == "not_reschedulable"
    assert backend.reschedules == []


def test_backend_outage_on_lookup(dm, backend):
    result = dm.handle("Track TRK1500")

    assert result["action"] == "service_error"
    assert result["payload"]["changes_made"] is False
    assert backend.reschedules == []


def test_confirm_without_pending_request_does_not_write(dm, backend):
    result = dm.handle("confirm")

    assert result["action"] == "nothing_to_confirm"
    assert backend.reschedules == []


def test_cancel_at_confirmation_makes_no_change(dm, backend):
    _, cancelled = say(dm, "Reschedule TRK1002 to Saturday morning", "cancel")

    assert cancelled["action"] == "reschedule_cancelled"
    assert backend.reschedules == []
    assert dm.state.pending_confirmation is False


def test_accepting_reschedule_offer_asks_for_date(dm):
    _, result = say(dm, "Why is my parcel TRK1001 delayed?", "yes")

    assert result["action"] == "ask_date"
    assert dm.state.goal == "reschedule_delivery"


def test_out_of_scope_mid_flow_keeps_state(dm):
    say(dm, "Reschedule TRK1002 to Saturday morning")
    result = dm.handle("what's the weather today?")

    assert result["action"] == "out_of_scope"
    assert result["payload"]["resume"] == "confirmation"
    assert dm.state.delivery_date == "2026-12-12"  # "today" not stored
    assert dm.state.pending_confirmation is True


def test_slot_taken_between_check_and_confirm(dm, backend):
    say(dm, "Reschedule TRK1002 to Saturday morning")
    backend.capacity["2026-12-12"]["10:00-12:00"] = 0  # someone else booked it

    result = dm.handle("confirm")

    assert result["action"] == "slot_unavailable"
    assert result["payload"]["reason"] == "taken_before_confirmation"
    assert backend.reschedules == []


def test_write_failure_reports_error_and_allows_retry(dm, backend):
    say(dm, "Reschedule TRK1002 to Saturday morning")
    original = backend.reschedule

    def broken(*args):
        raise ConnectionError("backend down")

    backend.reschedule = broken
    failed = dm.handle("confirm")
    assert failed["action"] == "service_error"
    assert failed["payload"]["changes_made"] is False
    assert dm.state.pending_confirmation is True

    backend.reschedule = original
    retried = dm.handle("confirm")
    assert retried["action"] == "reschedule_success"


def test_new_tracking_id_resets_old_request(dm):
    say(dm, "Reschedule TRK1001 to Saturday morning")
    result = dm.handle("TRK1002")

    assert dm.state.tracking_id == "TRK1002"
    assert dm.state.delivery_date is None
    assert dm.state.pending_confirmation is False
    assert result["action"] == "ask_date"


def test_empty_input(dm):
    assert dm.handle("   ")["action"] == "empty_input"


def test_restart_clears_state(dm):
    say(dm, "Reschedule TRK1002 to Saturday morning")
    result = dm.handle("start over")

    assert result["action"] == "restarted"
    assert dm.state.tracking_id is None


def test_goodbye_closes_without_writing(dm, backend):
    say(dm, "Reschedule TRK1002 to Saturday morning")
    pending = dm.handle("bye")
    closed = dm.handle("thank you")

    assert pending["action"] == "reschedule_cancelled"
    assert closed["action"] == "conversation_closed"
    assert backend.reschedules == []


def test_nlu_failure_is_handled():
    def failing_nlu(text, reference_date=None):
        raise RuntimeError("model file missing")

    manager = DialogueManager(MockBackend(REFERENCE), nlu=failing_nlu)
    result = manager.handle("Track TRK1001")

    assert result["action"] == "service_error"
    assert result["payload"]["operation"] == "understanding"


def test_every_returned_action_is_documented(dm):
    for message in [
        "hi",
        "Track TRK1001",
        "reschedule",
        "Saturday",
        "evening",
        "go ahead",
        "bye",
    ]:
        assert dm.handle(message)["action"] in ACTIONS
