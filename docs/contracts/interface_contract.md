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

## 2. Dialogue — Akesh (original shared example, owner to verify)
```json
{
  "action": "request_confirmation",
  "payload": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-04",
    "time_slot": "14:00-16:00"
  }
}
```

## 3. Backend — Aparna (original shared example, owner to verify)
```json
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
```

## 4. Response generation — Sandya (original shared signature, owner to verify)
```python
def generate_response(action: str, payload: dict) -> str:
    ...
```

Sections 2–4 preserve the original shared examples; their owners must confirm actual signatures, action names, error codes and integration behavior before merging. Section 1 documents the current NLU implementation.
