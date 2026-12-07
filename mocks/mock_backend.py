"""In-memory stand-in for the delivery backend.

Used by the dialogue manager and its tests until the real backend module
(backend/, owned by Person 3) is merged. It follows the shared backend
response contract:

    {"success": bool, "data": dict | None,
     "error_code": str | None, "message": str | None}

All data is synthetic. Dates are generated relative to a reference date so
runs are reproducible: the booking window is the 7 days after the
reference date.

Special cases built into the synthetic data:
* TRK1001  delayed (weather) and reschedulable
* TRK1002  in transit, on time, reschedulable
* TRK1003  already delivered -> not reschedulable
* TRK1500  lookup raises a simulated service outage
* reference+3 days, 14:00-16:00 slot is full (capacity 0)
* Sundays have no delivery slots
"""

from __future__ import annotations

import copy
from datetime import date, timedelta

SUPPORTED_SLOTS = ("10:00-12:00", "14:00-16:00", "16:00-18:00")
BOOKING_WINDOW_DAYS = 7
DEFAULT_CAPACITY = 3
OUTAGE_TRACKING_IDS = {"TRK1500"}
NON_RESCHEDULABLE = {"delivered", "returned", "cancelled"}


def _ok(data):
    return {"success": True, "data": data, "error_code": None, "message": None}


def _fail(code, message):
    return {"success": False, "data": None, "error_code": code, "message": message}


class MockBackend:
    """Synthetic shipments, slot capacity and a mock reschedule write."""

    def __init__(self, reference_date="2026-12-08"):
        self.reference = date.fromisoformat(str(reference_date))
        self.shipments = self._build_shipments()
        self.capacity = self._build_capacity()
        self.reschedules = []
        self._next_confirmation = 10001

    # ---------------------------------------------------------------
    # Synthetic data
    # ---------------------------------------------------------------

    def _window_message(self):
        first, last = self._day(1), self._day(BOOKING_WINDOW_DAYS)
        return f"Deliveries can be booked {first} to {last}."

    def _day(self, offset):
        return (self.reference + timedelta(days=offset)).isoformat()

    def _build_shipments(self):
        return {
            "TRK1001": {
                "tracking_id": "TRK1001",
                "status": "delayed",
                "carrier": "SwiftShip (synthetic)",
                "destination": "Kochi",
                "delivery_date": self._day(1),
                "time_slot": "10:00-12:00",
                "delay_reason": "Heavy rain disrupted line-haul at the Mumbai hub.",
                "latest_update": "Departed Mumbai hub after a 2-day hold.",
            },
            "TRK1002": {
                "tracking_id": "TRK1002",
                "status": "in_transit",
                "carrier": "SwiftShip (synthetic)",
                "destination": "Trivandrum",
                "delivery_date": self._day(2),
                "time_slot": "14:00-16:00",
                "delay_reason": None,
                "latest_update": "Arrived at Kochi sorting centre.",
            },
            "TRK1003": {
                "tracking_id": "TRK1003",
                "status": "delivered",
                "carrier": "SwiftShip (synthetic)",
                "destination": "Bengaluru",
                "delivery_date": self._day(-1),
                "time_slot": "16:00-18:00",
                "delay_reason": None,
                "latest_update": "Delivered and signed for.",
            },
        }

    def _build_capacity(self):
        capacity = {}
        for offset in range(1, BOOKING_WINDOW_DAYS + 1):
            day = self.reference + timedelta(days=offset)
            if day.weekday() == 6:  # Sunday: no deliveries
                slots = {slot: 0 for slot in SUPPORTED_SLOTS}
            else:
                slots = {slot: DEFAULT_CAPACITY for slot in SUPPORTED_SLOTS}
            capacity[day.isoformat()] = slots

        full_day = self._day(3)
        if full_day in capacity:
            capacity[full_day]["14:00-16:00"] = 0
        return capacity

    # ---------------------------------------------------------------
    # Lookups
    # ---------------------------------------------------------------

    def get_shipment(self, tracking_id):
        if tracking_id in OUTAGE_TRACKING_IDS:
            return _fail(
                "service_unavailable", "Tracking service timed out (simulated)."
            )
        shipment = self.shipments.get(tracking_id)
        if shipment is None:
            return _fail("not_found", f"No shipment found for {tracking_id}.")
        data = copy.deepcopy(shipment)
        data["reschedulable"] = data["status"] not in NON_RESCHEDULABLE
        return _ok(data)

    def get_bookable_dates(self):
        dates = [d for d, slots in self.capacity.items() if any(slots.values())]
        return _ok({"dates": dates})

    def get_available_slots(self, delivery_date):
        if delivery_date not in self.capacity:
            return _fail(
                "date_out_of_range",
                self._window_message(),
            )
        slots = {s: n for s, n in self.capacity[delivery_date].items() if n > 0}
        return _ok({"date": delivery_date, "slots": slots})

    def check_slot(self, delivery_date, time_slot):
        if delivery_date not in self.capacity:
            return _fail(
                "date_out_of_range",
                self._window_message(),
            )
        if time_slot not in SUPPORTED_SLOTS:
            return _fail("unsupported_slot", f"{time_slot} is not a delivery slot.")
        remaining = self.capacity[delivery_date][time_slot]
        return _ok({"available": remaining > 0, "remaining": remaining})

    # ---------------------------------------------------------------
    # Write
    # ---------------------------------------------------------------

    def reschedule(self, tracking_id, delivery_date, time_slot):
        lookup = self.get_shipment(tracking_id)
        if not lookup["success"]:
            return lookup
        if not lookup["data"]["reschedulable"]:
            return _fail(
                "not_reschedulable", f"{tracking_id} can no longer be rescheduled."
            )

        check = self.check_slot(delivery_date, time_slot)
        if not check["success"]:
            return check
        if not check["data"]["available"]:
            return _fail("slot_full", f"{delivery_date} {time_slot} is fully booked.")

        shipment = self.shipments[tracking_id]
        previous = {
            "delivery_date": shipment["delivery_date"],
            "time_slot": shipment["time_slot"],
        }

        self.capacity[delivery_date][time_slot] -= 1
        shipment["delivery_date"] = delivery_date
        shipment["time_slot"] = time_slot
        shipment["status"] = "rescheduled"

        confirmation_id = f"RSC{self._next_confirmation}"
        self._next_confirmation += 1

        record = {
            "tracking_id": tracking_id,
            "confirmation_id": confirmation_id,
            "status": "rescheduled",
            "delivery_date": delivery_date,
            "time_slot": time_slot,
            "previous_date": previous["delivery_date"],
            "previous_time_slot": previous["time_slot"],
        }
        self.reschedules.append(record)
        return _ok(dict(record))
