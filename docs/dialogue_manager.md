# Dialogue manager — Person 2 (Akesh)

The dialogue manager sits between the NLU (Person 1) and the backend (Person 3). The NLU reads one message at a time. The dialogue manager remembers the conversation, decides the next step, calls the backend, and returns an **action** that the response generator (Person 4) turns into text.

```
user text ──► parse_message() ──► DialogueManager.handle() ──► {"action", "payload"} ──► generate_response()
                  (NLU)              │  state across turns            │
                                     └──► backend: lookup / check / reschedule
```

## Files

| File | Contents |
|---|---|
| `dialogue/state.py` | `DialogueState` dataclass: goal, tracking ID, date, slot, shipment, confirmation flag, what the bot is waiting for |
| `dialogue/dialogue_manager.py` | `DialogueManager.handle(text)`: the decision logic; `ACTIONS`: every action it can return |
| `dialogue/cli.py` | Terminal demo of the module: `python -m dialogue.cli` |
| `mocks/mock_backend.py` | `MockBackend`: synthetic shipments and slot capacity used until `backend/` is merged |
| `tests/test_dialogue_manager.py` | 27 tests: the five use cases plus negative and edge cases |

## Run

```bash
python -m dialogue.cli                    # fixed reference date 2026-12-08
python -m dialogue.cli --show-state       # also print the state after each turn
python -m pytest tests/test_dialogue_manager.py -v
```

The fixed reference date makes weekday expressions reproducible: Friday = 2026-12-11, Saturday = 2026-12-12, Sunday = 2026-12-13, Monday = 2026-12-14.

## Conversation state

Stored in memory, one `DialogueState` per conversation. Only validated values are stored.

| Field | Meaning |
|---|---|
| `goal` | `track_shipment`, `check_delay` or `reschedule_delivery` |
| `tracking_id`, `delivery_date`, `time_slot` | The three slots |
| `shipment` | Backend record for `tracking_id` (looked up once per ID) |
| `preferred_time_slot` | A slot that was full; retried if the user changes the date |
| `pending_confirmation` | True only while the current validated request awaits "confirm" |
| `awaiting` | What the last turn asked for (used for re-prompting) |
| `last_outcome` | Backend result of the last successful reschedule |

## Decision flow per message

1. Empty input → `empty_input`. "start over" → `restarted`. "bye" / "thanks" → handled like cancel (the NLU has no goodbye intent).
2. Call `parse_message(text, reference_date)`. If the NLU raises, return `service_error`.
3. `confirm` → write only if `pending_confirmation` is true; otherwise `nothing_to_confirm`. "Yes" after a reschedule offer starts the reschedule flow.
4. `cancel` → drop the request without writing (`reschedule_cancelled`).
5. `out_of_scope` → `out_of_scope`, state unchanged.
6. Merge entities: `valid` values replace stored ones; `missing` never overwrites; a new tracking ID resets the old shipment and its request. Any date/slot change clears `pending_confirmation`.
7. Entity issues (`invalid`, `ambiguous`, `past_date`) → a clarification action; the bad value is not stored.
8. Next step from state: ask for tracking ID → look up shipment → answer status/delay (and offer reschedule) → ask date → ask slot (with real availability) → check capacity → `request_confirmation`.
9. On confirm, call `reschedule()`. Report success only from the backend response. If the slot filled up in the meantime, offer alternatives.

Design rule from the NLU contract: a write is never authorised from `ml_intent`. Confirmation must come from the NLU's rule intent `confirm` **and** a pending, validated request.

## Actions returned

`handle()` returns `{"action": str, "payload": dict}`.

| Action | When | Main payload keys |
|---|---|---|
| `ask_tracking_id` | No tracking ID yet | `goal` |
| `ask_date` | Reschedule needs a date | `available_dates`, `shipment`* |
| `ask_time_slot` | Date chosen, slot missing | `delivery_date`, `available_slots` {slot: remaining} |
| `request_confirmation` | Validated request ready | `tracking_id`, `delivery_date`, `time_slot`, `current_date`, `current_time_slot` |
| `ask_correction` | "Actually…" with no new value | current values |
| `shipment_status` | Status of an on-time shipment | `shipment`, `offer_reschedule`, `resume`* |
| `explain_delay` | Delay question, or shipment is delayed | `shipment` (incl. `delay_reason`), `offer_reschedule`, `resume`* |
| `already_scheduled` | Requested slot equals current one | `shipment` |
| `invalid_tracking_id` / `ambiguous_tracking_id` | NLU entity issue | `raw_value`, `expected_format` |
| `invalid_date` / `ambiguous_date` / `past_date` | NLU entity issue | `raw_value` |
| `invalid_time_slot` / `ambiguous_time_slot` | NLU entity issue | `raw_value` |
| `shipment_not_found` | Backend: unknown ID | `tracking_id` |
| `not_reschedulable` | Shipment delivered/cancelled | `shipment` |
| `date_unavailable` | Date outside booking window | `date`, `message`, `available_dates` |
| `no_slots_on_date` | Date has no capacity | `date`, `available_dates` |
| `slot_not_offered` | e.g. 12:00-13:00 is not a slot | `time_slot`, `available_slots` |
| `slot_unavailable` | Slot full (or taken before confirm) | `time_slot`, `reason`, `available_slots` |
| `service_error` | Backend/NLU failure | `operation`, `error_code`, `message`, `retry`, `changes_made: false` |
| `reschedule_success` | Backend write succeeded | `summary` (confirmation ID, new and previous date/slot) |
| `reschedule_cancelled` | User cancelled | `tracking_id`, current date/slot |
| `nothing_to_confirm` | "confirm" with nothing pending | `expected` |
| `conversation_closed` | "no"/"bye" with nothing pending | `last_outcome` |
| `greeting`, `out_of_scope`, `not_understood` | — | `resume` / `expected` |
| `empty_input`, `restarted` | — | — |

\* only when relevant (e.g. `shipment` is included on the turn it was first looked up).

## Backend interface expected (for Person 3)

Every method returns `{"success": bool, "data": dict | None, "error_code": str | None, "message": str | None}`. `MockBackend` implements this.

| Method | `data` on success | `error_code` values used |
|---|---|---|
| `get_shipment(tracking_id)` | shipment dict: `tracking_id`, `status`, `delivery_date`, `time_slot`, `delay_reason`, `reschedulable`, … | `not_found`, `service_unavailable` |
| `get_bookable_dates()` | `{"dates": [...]}` | — |
| `get_available_slots(date)` | `{"date", "slots": {slot: remaining}}` (only slots with capacity) | `date_out_of_range` |
| `check_slot(date, time_slot)` | `{"available": bool, "remaining": int}` | `date_out_of_range`, `unsupported_slot` |
| `reschedule(tracking_id, date, time_slot)` | `tracking_id`, `confirmation_id`, `status`, `delivery_date`, `time_slot`, `previous_date`, `previous_time_slot` | `not_found`, `not_reschedulable`, `slot_full`, `date_out_of_range`, `unsupported_slot`, `service_unavailable` |

Slots must match the NLU: `10:00-12:00`, `14:00-16:00`, `16:00-18:00`. Any other error code is treated as a service error, reported with `changes_made: false`. Exceptions raised by the backend are caught and reported the same way.

To switch to the real backend, pass it to the constructor: `DialogueManager(RealBackend(...))`.

## Design decisions

| Decision | Reason | Trade-off |
|---|---|---|
| Rule-based state machine, no LLM | Deterministic and testable; guarantees no write without confirmation and no invented outcomes | Less flexible phrasing; relies on NLU accuracy (hybrid test accuracy 69%) |
| Slot-first, intent-second | Entities from the NLU were 100% accurate in evaluation, intent was not; a message with a valid date counts as a reschedule step even if the intent is misread | A misread intent with no entities gets `not_understood` |
| Store only validated values | Missing/invalid input never erases good context | User must restate an invalid value |
| Corrections clear the confirmation and re-check capacity | Brief: "re-check anything that depended on it" | One extra backend call per correction |
| Keep a full slot as `preferred_time_slot` | "Friday afternoon" full → "make it Saturday" keeps afternoon | Preference is dropped if the user picks another slot |
| Backend injected into the constructor | Develop and test without waiting for `backend/`; swap with one line | Interface must be agreed with Person 3 |
| In-memory state | Phase I needs state within a conversation only | Lost on restart; persistence is a Phase II item |

## Tests

`tests/test_dialogue_manager.py` runs the real NLU with the mock backend.

| Test | Covers |
|---|---|
| `test_uc1_track_and_explain_delay` | UC1 tracking + delay explanation |
| `test_uc2_multi_turn_reschedule_with_slot_filling` | UC2 multi-turn slot filling, verifiable write |
| `test_uc3_several_details_in_one_message` | UC3 several details in one message |
| `test_uc4_correction_after_confirmation_prompt` | UC4 correction resets confirmation; old request not written |
| `test_uc5_full_slot_offers_alternatives_and_rechecks_on_date_change` | UC5 unavailable slot, alternatives, carried preference |
| 22 further tests | unknown/invalid/ambiguous IDs, past date, ambiguous time, unsupported slot, date outside window, day without slots, delivered shipment, lookup outage, confirm with nothing pending, cancel, goodbye, out-of-scope mid-flow, slot taken before confirm, write failure + retry, new ID mid-flow, empty input, restart, NLU failure |

## Known limitations

- Depends on NLU intent accuracy; ambiguous phrasing without entities is answered with `not_understood`.
- One shipment per conversation at a time; switching ID resets the request.
- No limit on repeated clarification attempts.
- State is not persisted across sessions (Phase II).
- `MockBackend` is a stand-in; the real `backend/` module must follow the interface above.
