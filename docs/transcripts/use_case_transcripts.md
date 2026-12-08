# Use-case transcripts

Generated 2026-12-08T05:26:40 on host `65484d87a718`, commit `418d524`, reference date 2026-12-08.

## UC1: Track a shipment and explain the delay

| Turn | User | Action | Assistant |
|---|---|---|---|
| 1 | Why is my parcel TRK1001 delayed? | `explain_delay` | Shipment TRK1001 to Kochi is delayed. It is scheduled for Wednesday 9 Dec 2026, morning (10:00-12:00). Reason for the delay: Heavy rain disrupted line-haul at the Mumbai hub. Latest update: Departed Mumbai hub after a 2-day hold. Would you like to reschedule? Reply 'yes' or tell me a new date. |

## UC2: Multi-turn reschedule with slot filling

| Turn | User | Action | Assistant |
|---|---|---|---|
| 1 | I want to reschedule my delivery | `ask_tracking_id` | Please share your tracking ID (for example TRK1001). |
| 2 | TRK1002 | `ask_date` | Shipment TRK1002 to Trivandrum is in transit. It is scheduled for Thursday 10 Dec 2026, afternoon (14:00-16:00). Which date would you like? Dates with free slots: Wednesday 9 Dec 2026, Thursday 10 Dec 2026, Friday 11 Dec 2026, Saturday 12 Dec 2026, Monday 14 Dec 2026, Tuesday 15 Dec 2026. |
| 3 | Saturday | `ask_time_slot` | On Saturday 12 Dec 2026 these slots are free: morning (10:00-12:00), 3 left; afternoon (14:00-16:00), 3 left; evening (16:00-18:00), 3 left. Which one would you like? |
| 4 | morning | `request_confirmation` | Please confirm: move TRK1002 from Thursday 10 Dec 2026, afternoon (14:00-16:00) to Saturday 12 Dec 2026, morning (10:00-12:00). Reply 'confirm' to go ahead or 'cancel' to keep your current slot. |
| 5 | confirm | `reschedule_success` | Done. TRK1002 has been rescheduled to Saturday 12 Dec 2026, morning (10:00-12:00) (previously Thursday 10 Dec 2026, afternoon (14:00-16:00)). Confirmation ID: RSC10001. Is there anything else I can help with? |

## UC3: Several details in one message

| Turn | User | Action | Assistant |
|---|---|---|---|
| 1 | Reschedule TRK1002 to Saturday morning | `request_confirmation` | Shipment TRK1002 to Trivandrum is in transit. It is scheduled for Thursday 10 Dec 2026, afternoon (14:00-16:00). Please confirm: move TRK1002 from Thursday 10 Dec 2026, afternoon (14:00-16:00) to Saturday 12 Dec 2026, morning (10:00-12:00). Reply 'confirm' to go ahead or 'cancel' to keep your current slot. |
| 2 | confirm | `reschedule_success` | Done. TRK1002 has been rescheduled to Saturday 12 Dec 2026, morning (10:00-12:00) (previously Thursday 10 Dec 2026, afternoon (14:00-16:00)). Confirmation ID: RSC10001. Is there anything else I can help with? |

## UC4: User correction after the confirmation prompt

| Turn | User | Action | Assistant |
|---|---|---|---|
| 1 | Reschedule TRK1002 to Saturday morning | `request_confirmation` | Shipment TRK1002 to Trivandrum is in transit. It is scheduled for Thursday 10 Dec 2026, afternoon (14:00-16:00). Please confirm: move TRK1002 from Thursday 10 Dec 2026, afternoon (14:00-16:00) to Saturday 12 Dec 2026, morning (10:00-12:00). Reply 'confirm' to go ahead or 'cancel' to keep your current slot. |
| 2 | make it Monday instead | `request_confirmation` | Please confirm: move TRK1002 from Thursday 10 Dec 2026, afternoon (14:00-16:00) to Monday 14 Dec 2026, morning (10:00-12:00). Reply 'confirm' to go ahead or 'cancel' to keep your current slot. |
| 3 | confirm | `reschedule_success` | Done. TRK1002 has been rescheduled to Monday 14 Dec 2026, morning (10:00-12:00) (previously Thursday 10 Dec 2026, afternoon (14:00-16:00)). Confirmation ID: RSC10001. Is there anything else I can help with? |

## UC5: Full slot, alternatives, date change keeps the preferred slot

| Turn | User | Action | Assistant |
|---|---|---|---|
| 1 | Reschedule TRK1001 to Friday afternoon | `slot_unavailable` | Shipment TRK1001 to Kochi is delayed. It is scheduled for Wednesday 9 Dec 2026, morning (10:00-12:00). Sorry, afternoon (14:00-16:00) on Friday 11 Dec 2026 is fully booked. Available on that day: morning (10:00-12:00), 3 left; evening (16:00-18:00), 3 left. Pick one of these, or tell me another date. |
| 2 | Actually make it Saturday | `request_confirmation` | Please confirm: move TRK1001 from Wednesday 9 Dec 2026, morning (10:00-12:00) to Saturday 12 Dec 2026, afternoon (14:00-16:00). Reply 'confirm' to go ahead or 'cancel' to keep your current slot. |
| 3 | confirm | `reschedule_success` | Done. TRK1001 has been rescheduled to Saturday 12 Dec 2026, afternoon (14:00-16:00) (previously Wednesday 9 Dec 2026, morning (10:00-12:00)). Confirmation ID: RSC10001. Is there anything else I can help with? |

