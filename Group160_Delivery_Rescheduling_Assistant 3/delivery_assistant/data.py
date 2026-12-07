"""Synthetic shipment and delivery-slot data for Group 160."""
from copy import deepcopy

SHIPMENTS = {
    "TRK1001": {
        "tracking_id": "TRK1001", "customer_name": "Aarav",
        "status": "Delayed", "carrier": "NorthStar Logistics",
        "origin": "Pune", "destination": "Bengaluru",
        "expected_date": "2026-12-07", "current_window": "10:00-13:00",
        "delay_reason": "Weather disruption at the regional sorting hub",
        "latest_update": "Shipment reached the Bengaluru delivery hub"
    },
    "TRK1002": {
        "tracking_id": "TRK1002", "customer_name": "Meera",
        "status": "Out for delivery", "carrier": "BlueRoute",
        "origin": "Hyderabad", "destination": "Bengaluru",
        "expected_date": "2026-12-07", "current_window": "14:00-17:00",
        "delay_reason": None,
        "latest_update": "Shipment is with the local delivery partner"
    },
    "TRK1003": {
        "tracking_id": "TRK1003", "customer_name": "Kabir",
        "status": "Delayed", "carrier": "NorthStar Logistics",
        "origin": "Chennai", "destination": "Bengaluru",
        "expected_date": "2026-12-08", "current_window": "09:00-12:00",
        "delay_reason": "Vehicle capacity constraint",
        "latest_update": "Shipment is awaiting the next dispatch"
    }
}

# Capacity is synthetic. A slot is available only when remaining capacity > 0.
SLOT_CAPACITY = {
    "2026-12-08": {"09:00-12:00": 2, "12:00-15:00": 0, "15:00-18:00": 3},
    "2026-12-09": {"09:00-12:00": 1, "12:00-15:00": 2, "15:00-18:00": 0},
    "2026-12-10": {"09:00-12:00": 0, "12:00-15:00": 2, "15:00-18:00": 2},
}

def get_shipment(tracking_id):
    record = SHIPMENTS.get(tracking_id.strip().upper())
    return deepcopy(record) if record else None

def available_slots(date):
    return {slot: count for slot, count in SLOT_CAPACITY.get(date, {}).items() if count > 0}

def reserve_slot(date, slot):
    """Mock write operation. Decrements capacity only when capacity exists."""
    if date not in SLOT_CAPACITY or slot not in SLOT_CAPACITY[date]:
        return False, "The requested slot is not in the mock schedule."
    if SLOT_CAPACITY[date][slot] <= 0:
        return False, "The requested slot is full."
    SLOT_CAPACITY[date][slot] -= 1
    return True, "Slot reserved in the mock delivery service."
