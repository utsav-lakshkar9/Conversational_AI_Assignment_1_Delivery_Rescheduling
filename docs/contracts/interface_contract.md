# Shared component interface contract

## 1. NLU — Utsav (implemented)

```python
from nlu.nlu_pipeline import parse_message

result = parse_message(
    "Reschedule TRK1001 to tomorrow afternoon",
    reference_date="2026-12-04",
)
```

Signature: `parse_message(text: str, reference_date=None) -> dict`. Reference date accepts an ISO date string, date or datetime; omitted means current date in Asia/Kolkata. A supplied datetime uses its date component. The pipeline is cached per process and does not maintain conversational state.

### Output schema
| Field | Type | Meaning |
|---|---|---|
| intent | str | Final intent |
| entities | dict | All three normalized entity keys; null for non-valid entities |
| confidence | float or null | ML confidence for ML decisions; null for rule decisions |
| intent_source | str | ml or rule |
| ml_intent | str | Original classifier intent after its threshold |
| ml_confidence | float | Original classifier confidence |
| entity_details | dict | Per-entity raw_value, value and status |
| entity_issues | dict | Only invalid, ambiguous or past_date statuses |

Supported intents: track_shipment, check_delay, reschedule_delivery, provide_details, correct_details, confirm, cancel, out_of_scope, unknown, greeting.

Illustrative result (ML diagnostic values are examples, not measured predictions):
```json
{
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-05",
    "time_slot": "14:00-16:00"
  },
  "confidence": null,
  "intent_source": "rule",
  "ml_intent": "reschedule_delivery",
  "ml_confidence": 0.85,
  "entity_details": {
    "tracking_id": {"raw_value": "TRK1001", "value": "TRK1001", "status": "valid"},
    "delivery_date": {"raw_value": "tomorrow", "value": "2026-12-05", "status": "valid"},
    "time_slot": {"raw_value": "afternoon", "value": "14:00-16:00", "status": "valid"}
  },
  "entity_issues": {}
}
```

### Entity conventions
- tracking_id: uppercase TRK followed by exactly four digits; syntactic validity does not establish existence.
- delivery_date: YYYY-MM-DD; numeric non-ISO dates use DMY preference. Weekday expressions resolve to the next occurrence including today, except next same weekday is seven days ahead and last weekday is strictly past.
- time_slot: HH:MM-HH:MM; morning 10:00-12:00, afternoon 14:00-16:00, evening 16:00-18:00. Explicit increasing ranges may be syntactically valid even if unsupported by backend capacity.

| Status | Meaning | Integration guidance |
|---|---|---|
| valid | Normalized value available | Validate against backend where applicable |
| missing | No candidate found | Retain existing state or ask if required |
| invalid | Candidate cannot be normalized | Ask for correction |
| ambiguous | Multiple candidates or underspecified expression | Ask for clarification |
| past_date | Date precedes reference date | Ask for a non-past date |

raw_value may be a string, list or null. A past date can retain its normalized value in entity_details, but entities.delivery_date is null. Missing entities are not listed in entity_issues.

### Confirmation and integration
Rules take precedence over ML. When no rule matches and ML predicts confirm, final intent becomes unknown, intent_source is rule, confidence is null and ML diagnostics are preserved. Never authorize a write from ml_intent. The dialogue manager must independently require a pending request and explicit confirmation of its current validated details. Corrections invalidate previous confirmation; recheck availability and validate backend success before reporting completion. Do not overwrite stored valid slots with missing values; resolve invalid or ambiguous corrections before proceeding.

## 2. Dialogue — Akesh (implemented)

```python
from dialogue.dialogue_manager import DialogueManager
from mocks.mock_backend import MockBackend   # replace with the real backend

manager = DialogueManager(MockBackend("2026-12-08"), reference_date="2026-12-08")
result = manager.handle("Reschedule TRK1002 to Saturday morning")
```

`handle(text: str) -> {"action": str, "payload": dict}`. One `DialogueManager` per conversation; state is in `manager.state`. Example:

```json
{
  "action": "request_confirmation",
  "payload": {
    "tracking_id": "TRK1002",
    "delivery_date": "2026-12-12",
    "time_slot": "10:00-12:00",
    "current_date": "2026-12-10",
    "current_time_slot": "14:00-16:00"
  }
}
```

The full action list with payload keys, and the backend methods the dialogue manager calls (`get_shipment`, `get_bookable_dates`, `get_available_slots`, `check_slot`, `reschedule`), are in [dialogue_manager.md](../dialogue_manager.md). Backend and response owners should confirm against that document.

## 3. Backend (implemented: `backend/delivery_service.py`)

```python
from backend.delivery_service import DeliveryService

service = DeliveryService()            # loads data/mock_backend/*.json
service.reschedule("TRK1002", "2026-12-12", "10:00-12:00")
```

Every method returns the same shape:

```json
{
  "success": true,
  "data": {
    "tracking_id": "TRK1002",
    "confirmation_id": "RSC10001",
    "status": "rescheduled",
    "delivery_date": "2026-12-12",
    "time_slot": "10:00-12:00",
    "previous_date": "2026-12-10",
    "previous_time_slot": "14:00-16:00"
  },
  "error_code": null,
  "message": null
}
```

Methods: `get_shipment`, `get_bookable_dates`, `get_available_slots`, `check_slot`, `reschedule`. Error codes: `not_found`, `not_reschedulable`, `slot_full`, `date_out_of_range`, `unsupported_slot`, `service_unavailable`. Details and the data each method returns are in [dialogue_manager.md](../dialogue_manager.md#backend-interface-expected-for-person-3). `mocks/mock_backend.py` implements the same interface in memory for tests.

Synthetic data (`data/mock_backend/`) is generated for reference date 2026-12-08: booking window 2026-12-09 to 2026-12-15, Friday 2026-12-11 14:00-16:00 full, Sunday 2026-12-13 no slots, TRK1003 delivered, TRK1500 simulates an outage. Writes change the in-memory copy only.

## 4. Response generation (implemented: `response/generator.py`)

```python
from response import generate_response

generate_response(action: str, payload: dict) -> str
```

One deterministic template per dialogue action (`TEMPLATES` covers every name in `dialogue.dialogue_manager.ACTIONS`; a test enforces this). Templates only state values from the payload, so replies never invent IDs, dates or outcomes, and each reply ends with the user's next step.

## 5. Application (`app.py`)

`build_assistant(reference_date)` returns a `DialogueManager` wired to a fresh `DeliveryService`; `chat(manager, text)` returns the reply text for one message. Start the assistant with `python app.py`.

Module ownership is recorded in the report's contribution matrix.
