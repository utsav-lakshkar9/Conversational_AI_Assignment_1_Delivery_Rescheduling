"""Delivery backend service.

Mock delivery system backed by synthetic JSON data:

    data/mock_backend/shipments.json      list of shipments
    data/mock_backend/slot_capacity.json  {date: {slot: remaining capacity}}

Every public method returns the shared backend response shape:

    {"success": bool, "data": dict | None,
     "error_code": str | None, "message": str | None}

The data is generated for reference date 2026-12-08 (a Tuesday): the
booking window is 2026-12-09 to 2026-12-15, Friday 2026-12-11 14:00-16:00
is full and Sunday 2026-12-13 has no slots.

Writes (reschedules) change the in-memory copy only, so every new
DeliveryService starts from the same data. This keeps tests and
demonstrations reproducible.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "mock_backend"

SUPPORTED_SLOTS = ("10:00-12:00", "14:00-16:00", "16:00-18:00")

# Shipments in these states can no longer be moved.
NON_RESCHEDULABLE = {"delivered", "returned", "cancelled"}

# Tracking IDs whose lookup simulates a backend outage (for failure tests).
OUTAGE_TRACKING_IDS = {"TRK1500"}


def _ok(data):
    return {"success": True, "data": data, "error_code": None, "message": None}


def _fail(code, message):
    return {"success": False, "data": None, "error_code": code, "message": message}


class DeliveryService:
    """Synthetic shipment lookup, slot availability and mock reschedule."""

    def __init__(self, data_dir=DATA_DIR):
        self.data_dir = Path(data_dir)

        shipments = self._load_json("shipments.json")
        self.shipments = {item["tracking_id"]: item for item in shipments}

        self.capacity = self._load_json("slot_capacity.json")

        self.reschedules = []
        self._next_confirmation = 10001

    def _load_json(self, filename):
        path = self.data_dir / filename
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)

    def _window_message(self):
        dates = sorted(self.capacity)
        return f"Deliveries can be booked from {dates[0]} to {dates[-1]}."

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------

    def get_shipment(self, tracking_id):
        """Return one shipment with a computed 'reschedulable' flag."""

        if tracking_id in OUTAGE_TRACKING_IDS:
            return _fail(
                "service_unavailable", "Tracking service timed out (simulated)."
            )

        shipment = self.shipments.get(tracking_id)
        if shipment is None:
            return _fail("not_found", f"No shipment found for {tracking_id}.")

        data = copy.deepcopy(shipment)  # callers must not change our data
        data["reschedulable"] = data["status"] not in NON_RESCHEDULABLE
        return _ok(data)

    def get_bookable_dates(self):
        """Dates in the booking window that still have free capacity."""

        dates = sorted(
            day
            for day, slots in self.capacity.items()
            if any(remaining > 0 for remaining in slots.values())
        )
        return _ok({"dates": dates})

    def get_available_slots(self, delivery_date):
        """Slots with free capacity on one date."""

        if delivery_date not in self.capacity:
            return _fail("date_out_of_range", self._window_message())

        slots = {
            slot: remaining
            for slot, remaining in self.capacity[delivery_date].items()
            if remaining > 0
        }
        return _ok({"date": delivery_date, "slots": slots})

    def check_slot(self, delivery_date, time_slot):
        """Whether one slot on one date can take another delivery."""

        if delivery_date not in self.capacity:
            return _fail("date_out_of_range", self._window_message())

        if time_slot not in SUPPORTED_SLOTS:
            return _fail(
                "unsupported_slot",
                f"{time_slot} is not a delivery slot. "
                f"Slots: {', '.join(SUPPORTED_SLOTS)}.",
            )

        remaining = self.capacity[delivery_date].get(time_slot, 0)
        return _ok({"available": remaining > 0, "remaining": remaining})

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def reschedule(self, tracking_id, delivery_date, time_slot):
        """Move a delivery to a new date and slot.

        Everything is validated again here, because the backend must not
        trust that the caller checked it (capacity can change between the
        check and the confirmation).
        """

        lookup = self.get_shipment(tracking_id)
        if not lookup["success"]:
            return lookup

        if not lookup["data"]["reschedulable"]:
            return _fail(
                "not_reschedulable",
                f"{tracking_id} is {lookup['data']['status']} and cannot be "
                "rescheduled.",
            )

        check = self.check_slot(delivery_date, time_slot)
        if not check["success"]:
            return check

        if not check["data"]["available"]:
            return _fail("slot_full", f"{delivery_date} {time_slot} is fully booked.")

        shipment = self.shipments[tracking_id]
        record = {
            "tracking_id": tracking_id,
            "confirmation_id": f"RSC{self._next_confirmation}",
            "status": "rescheduled",
            "delivery_date": delivery_date,
            "time_slot": time_slot,
            "previous_date": shipment["delivery_date"],
            "previous_time_slot": shipment["time_slot"],
        }

        self._next_confirmation += 1
        self.capacity[delivery_date][time_slot] -= 1
        shipment["delivery_date"] = delivery_date
        shipment["time_slot"] = time_slot
        shipment["status"] = "rescheduled"
        self.reschedules.append(record)

        return _ok(dict(record))
