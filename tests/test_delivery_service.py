"""Tests for the delivery backend service (synthetic data, reference 2026-12-08)."""

import pytest

from backend.delivery_service import DeliveryService


@pytest.fixture
def svc():
    return DeliveryService()


def test_data_loaded(svc):
    assert set(svc.shipments) == {"TRK1001", "TRK1002", "TRK1003"}
    assert len(svc.capacity) == 7


def test_lookup_existing_shipment(svc):
    result = svc.get_shipment("TRK1001")

    assert result["success"] is True
    assert result["data"]["status"] == "delayed"
    assert result["data"]["delay_reason"]
    assert result["data"]["reschedulable"] is True


def test_lookup_returns_a_copy(svc):
    svc.get_shipment("TRK1001")["data"]["status"] = "changed"

    assert svc.shipments["TRK1001"]["status"] == "delayed"


def test_delivered_shipment_not_reschedulable(svc):
    assert svc.get_shipment("TRK1003")["data"]["reschedulable"] is False


def test_unknown_shipment(svc):
    result = svc.get_shipment("TRK9999")

    assert result["success"] is False
    assert result["error_code"] == "not_found"


def test_simulated_outage(svc):
    assert svc.get_shipment("TRK1500")["error_code"] == "service_unavailable"


def test_bookable_dates_exclude_day_without_capacity(svc):
    dates = svc.get_bookable_dates()["data"]["dates"]

    assert "2026-12-13" not in dates  # Sunday
    assert dates == sorted(dates)
    assert dates[0] == "2026-12-09"


def test_available_slots_hide_full_slot(svc):
    slots = svc.get_available_slots("2026-12-11")["data"]["slots"]

    assert "14:00-16:00" not in slots
    assert slots == {"10:00-12:00": 3, "16:00-18:00": 3}


def test_available_slots_outside_window(svc):
    assert svc.get_available_slots("2026-12-30")["error_code"] == "date_out_of_range"


def test_check_slot(svc):
    assert svc.check_slot("2026-12-12", "10:00-12:00")["data"] == {
        "available": True,
        "remaining": 3,
    }
    assert svc.check_slot("2026-12-11", "14:00-16:00")["data"]["available"] is False
    unsupported = svc.check_slot("2026-12-12", "12:00-13:00")
    assert unsupported["error_code"] == "unsupported_slot"


def test_reschedule_success_updates_data(svc):
    result = svc.reschedule("TRK1002", "2026-12-12", "10:00-12:00")

    assert result["success"] is True
    assert result["data"] == {
        "tracking_id": "TRK1002",
        "confirmation_id": "RSC10001",
        "status": "rescheduled",
        "delivery_date": "2026-12-12",
        "time_slot": "10:00-12:00",
        "previous_date": "2026-12-10",
        "previous_time_slot": "14:00-16:00",
    }
    assert svc.capacity["2026-12-12"]["10:00-12:00"] == 2
    assert svc.get_shipment("TRK1002")["data"]["delivery_date"] == "2026-12-12"
    assert len(svc.reschedules) == 1


def test_confirmation_ids_increase(svc):
    first = svc.reschedule("TRK1002", "2026-12-12", "10:00-12:00")
    second = svc.reschedule("TRK1001", "2026-12-14", "16:00-18:00")

    assert first["data"]["confirmation_id"] == "RSC10001"
    assert second["data"]["confirmation_id"] == "RSC10002"


@pytest.mark.parametrize(
    "args, code",
    [
        (("TRK9999", "2026-12-12", "10:00-12:00"), "not_found"),
        (("TRK1003", "2026-12-12", "10:00-12:00"), "not_reschedulable"),
        (("TRK1001", "2026-12-11", "14:00-16:00"), "slot_full"),
        (("TRK1001", "2026-12-30", "10:00-12:00"), "date_out_of_range"),
        (("TRK1001", "2026-12-12", "12:00-13:00"), "unsupported_slot"),
        (("TRK1500", "2026-12-12", "10:00-12:00"), "service_unavailable"),
    ],
)
def test_reschedule_failures_change_nothing(svc, args, code):
    before = {day: dict(slots) for day, slots in svc.capacity.items()}

    result = svc.reschedule(*args)

    assert result["success"] is False
    assert result["error_code"] == code
    assert svc.capacity == before
    assert svc.reschedules == []


def test_each_instance_starts_from_the_files():
    first = DeliveryService()
    first.reschedule("TRK1002", "2026-12-12", "10:00-12:00")

    assert DeliveryService().capacity["2026-12-12"]["10:00-12:00"] == 3
