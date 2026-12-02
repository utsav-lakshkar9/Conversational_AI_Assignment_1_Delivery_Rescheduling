NLU output contract – Utsav
{
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-04",
    "time_slot": "14:00-16:00"
  }
}

Dialogue output contract – Akesh
{
  "action": "request_confirmation",
  "payload": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-04",
    "time_slot": "14:00-16:00"
  }
}

Backend output contract – Aparna
{
  "success": true,
  "data": {
    "tracking_id": "TRK1001",
    "confirmation_id": "RSC10001",
    "status": "rescheduled"
  },
  "error_code": null,
  "message": null
}

Response generation contract – Sandya
def generate_response(action: str, payload: dict) -> str:
    ...