"""Response generation: turn dialogue actions into user-facing text.

generate_response(action, payload) is called once per turn with the
action returned by DialogueManager.handle(). Templates are deterministic
and only state facts that are in the payload, so the assistant never
invents an ID, a date or an outcome. Each reply ends with what the user
can do next.
"""

from __future__ import annotations

from datetime import date

SLOT_NAMES = {
    "10:00-12:00": "morning",
    "14:00-16:00": "afternoon",
    "16:00-18:00": "evening",
}

STATUS_TEXT = {
    "delayed": "delayed",
    "in_transit": "in transit",
    "out_for_delivery": "out for delivery",
    "delivered": "delivered",
    "rescheduled": "rescheduled",
}

# What to say next, keyed by what the dialogue manager is waiting for.
NEXT_STEP = {
    "tracking_id": "Please share your tracking ID (for example TRK1001).",
    "delivery_date": "Which date would you like?",
    "time_slot": "Which time slot would you like: morning, afternoon or evening?",
    "confirmation": (
        "Reply 'confirm' to go ahead or 'cancel' to keep your current slot."
    ),
    "reschedule_offer": (
        "Would you like to reschedule? Reply 'yes' or tell me a new date."
    ),
    None: "I can track a shipment, explain a delay or reschedule a delivery.",
}


# ----------------------------------------------------------------------
# Formatting helpers
# ----------------------------------------------------------------------


def fmt_date(value):
    """2026-12-12 -> 'Saturday 12 Dec 2026'."""

    if not value:
        return "an unknown date"
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{day:%A} {day.day} {day:%b %Y}"


def fmt_slot(slot):
    """'14:00-16:00' -> 'afternoon (14:00-16:00)'."""

    if not slot:
        return "an unknown time"
    name = SLOT_NAMES.get(slot)
    return f"{name} ({slot})" if name else slot


def fmt_slots(slots):
    return "; ".join(
        f"{fmt_slot(slot)}, {left} left" for slot, left in slots.items()
    )


def fmt_dates(dates):
    return ", ".join(fmt_date(day) for day in dates)


def next_step(awaiting):
    return NEXT_STEP.get(awaiting, NEXT_STEP[None])


def shipment_line(shipment):
    """One-sentence status summary of a shipment."""

    status = STATUS_TEXT.get(shipment.get("status"), shipment.get("status", "unknown"))
    if shipment.get("status") == "delivered":
        return (
            f"Shipment {shipment['tracking_id']} to "
            f"{shipment.get('destination', 'its destination')} was delivered on "
            f"{fmt_date(shipment.get('delivery_date'))}, "
            f"{fmt_slot(shipment.get('time_slot'))}."
        )
    return (
        f"Shipment {shipment['tracking_id']} to "
        f"{shipment.get('destination', 'its destination')} "
        f"is {status}. It is scheduled for {fmt_date(shipment.get('delivery_date'))}, "
        f"{fmt_slot(shipment.get('time_slot'))}."
    )


def with_shipment(payload, text):
    """Prefix the shipment summary on the turn it was first looked up."""

    shipment = payload.get("shipment")
    return f"{shipment_line(shipment)} {text}" if shipment else text


# ----------------------------------------------------------------------
# Templates, one per dialogue action
# ----------------------------------------------------------------------


def _shipment_status(p):
    text = shipment_line(p["shipment"])
    update = p["shipment"].get("latest_update")
    if update:
        text += f" Latest update: {update}"
    return _add_follow_up(p, text)


def _explain_delay(p):
    shipment = p["shipment"]
    text = shipment_line(shipment)
    reason = shipment.get("delay_reason")
    if reason:
        text += f" Reason for the delay: {reason}"
    else:
        text += " There is no delay on record."
    update = shipment.get("latest_update")
    if update:
        text += f" Latest update: {update}"
    return _add_follow_up(p, text)


def _add_follow_up(p, text):
    if p.get("offer_reschedule"):
        return f"{text} {NEXT_STEP['reschedule_offer']}"
    if p.get("resume"):
        return f"{text} {next_step(p['resume'])}"
    return text


def _request_confirmation(p):
    return with_shipment(
        p,
        f"Please confirm: move {p['tracking_id']} from {fmt_date(p['current_date'])}, "
        f"{fmt_slot(p['current_time_slot'])} to {fmt_date(p['delivery_date'])}, "
        f"{fmt_slot(p['time_slot'])}. {NEXT_STEP['confirmation']}",
    )


def _reschedule_success(p):
    s = p["summary"]
    return (
        f"Done. {s['tracking_id']} has been rescheduled to "
        f"{fmt_date(s['delivery_date'])}, "
        f"{fmt_slot(s['time_slot'])} (previously {fmt_date(s['previous_date'])}, "
        f"{fmt_slot(s['previous_time_slot'])}). Confirmation ID: "
        f"{s['confirmation_id']}. "
        "Is there anything else I can help with?"
    )


def _reschedule_cancelled(p):
    if p.get("current_date"):
        kept = (
            f" {p['tracking_id']} stays on {fmt_date(p['current_date'])}, "
            f"{fmt_slot(p['current_time_slot'])}."
        )
    else:
        kept = ""
    return f"OK, I have not changed anything.{kept} Anything else I can help with?"


def _slot_unavailable(p):
    why = (
        "was just taken by another booking"
        if p.get("reason") == "taken_before_confirmation"
        else "is fully booked"
    )
    return with_shipment(
        p,
        f"Sorry, {fmt_slot(p['time_slot'])} on {fmt_date(p['delivery_date'])} {why}. "
        f"Available on that day: {fmt_slots(p['available_slots'])}. "
        "Pick one of these, or tell me another date.",
    )


def _no_slots_on_date(p):
    return with_shipment(
        p,
        f"There are no delivery slots left on {fmt_date(p['date'])}. "
        f"Dates with free slots: {fmt_dates(p['available_dates'])}. Which date would "
        "you like?",
    )


def _date_unavailable(p):
    return with_shipment(
        p,
        f"{fmt_date(p['date'])} is outside the booking window. "
        f"Dates with free slots: {fmt_dates(p['available_dates'])}. Which date would "
        "you like?",
    )


def _slot_not_offered(p):
    return with_shipment(
        p,
        f"{p['time_slot']} is not one of our delivery slots. "
        f"On {fmt_date(p['delivery_date'])} you can choose: "
        f"{fmt_slots(p['available_slots'])}.",
    )


def _not_reschedulable(p):
    shipment = p.get("shipment")
    if shipment:
        status = STATUS_TEXT.get(shipment.get("status"), shipment.get("status"))
        return (
            f"Shipment {shipment['tracking_id']} is {status}, so its delivery can no "
            "longer be rescheduled. Is there anything else I can help with?"
        )
    return (
        "This shipment can no longer be rescheduled. "
        "Is there anything else I can help with?"
    )


def _service_error(p):
    operation = p.get("operation", "delivery")
    text = f"Sorry, the {operation} service is not responding right now."
    if p.get("changes_made") is False:
        text += " No changes were made."
    if p.get("retry"):
        text += " Please try again in a moment."
    return text


def _ask_correction(p):
    current = []
    if p.get("tracking_id"):
        current.append(f"tracking ID {p['tracking_id']}")
    if p.get("delivery_date"):
        current.append(f"date {fmt_date(p['delivery_date'])}")
    if p.get("time_slot"):
        current.append(f"slot {fmt_slot(p['time_slot'])}")
    so_far = f" So far I have: {', '.join(current)}." if current else ""
    return f"Sure, what would you like to change?{so_far}"


def _conversation_closed(p):
    outcome = p.get("last_outcome")
    if outcome:
        return (
            f"Thanks! Your reschedule {outcome['confirmation_id']} is confirmed. "
            "Goodbye."
        )
    return (
        "OK. If you need help with a delivery later, just send your tracking ID. "
        "Goodbye."
    )


TEMPLATES = {
    # prompts
    "ask_tracking_id": lambda p: NEXT_STEP["tracking_id"],
    "ask_date": lambda p: with_shipment(
        p,
        "Which date would you like? Dates with free slots: "
        f"{fmt_dates(p['available_dates'])}.",
    ),
    "ask_time_slot": lambda p: with_shipment(
        p,
        f"On {fmt_date(p['delivery_date'])} these slots are free: "
        f"{fmt_slots(p['available_slots'])}. Which one would you like?",
    ),
    "request_confirmation": _request_confirmation,
    "ask_correction": _ask_correction,
    # information
    "shipment_status": _shipment_status,
    "explain_delay": _explain_delay,
    "already_scheduled": lambda p: (
        f"{p['shipment']['tracking_id']} is already scheduled for "
        f"{fmt_date(p['shipment']['delivery_date'])}, "
        f"{fmt_slot(p['shipment']['time_slot'])}. "
        "Which other date would you like?"
    ),
    # clarification
    "invalid_tracking_id": lambda p: (
        f"'{p['raw_value']}' doesn't look like a tracking ID. "
        f"It should be {p['expected_format']}, for example TRK1001."
    ),
    "ambiguous_tracking_id": lambda p: (
        f"I found more than one tracking ID ({', '.join(p['raw_value'])}). "
        "Which shipment do you mean?"
    ),
    "invalid_date": lambda p: (
        f"I couldn't understand the date '{p['raw_value']}'. "
        "Please give a date like 'Saturday' or '12 December'."
    ),
    "ambiguous_date": lambda p: (
        f"'{_text(p['raw_value'])}' could mean more than one day. Which exact date "
        "would you like?"
    ),
    "past_date": lambda p: (
        f"'{_text(p['raw_value'])}' is in the past. Please choose a future date."
    ),
    "invalid_time_slot": lambda p: (
        f"I couldn't use the time '{_text(p['raw_value'])}'. "
        "Please choose morning (10:00-12:00), afternoon (14:00-16:00) or evening "
        "(16:00-18:00)."
    ),
    "ambiguous_time_slot": lambda p: (
        f"Do you mean AM or PM for '{_text(p['raw_value'])}'? "
        "You can also say morning, afternoon or evening."
    ),
    # backend validation
    "shipment_not_found": lambda p: (
        f"I couldn't find a shipment with tracking ID {p['tracking_id']}. "
        "Please check the ID and send it again."
    ),
    "not_reschedulable": _not_reschedulable,
    "date_unavailable": _date_unavailable,
    "no_slots_on_date": _no_slots_on_date,
    "slot_not_offered": _slot_not_offered,
    "slot_unavailable": _slot_unavailable,
    "service_error": _service_error,
    # outcomes and conversation control
    "reschedule_success": _reschedule_success,
    "reschedule_cancelled": _reschedule_cancelled,
    "nothing_to_confirm": lambda p: (
        f"There is nothing waiting for confirmation yet. {next_step(p.get('expected'))}"
    ),
    "conversation_closed": _conversation_closed,
    "greeting": lambda p: (
        "Hello! I can track a shipment, explain a delay or reschedule a delivery."
        + (f" {next_step(p['resume'])}" if p.get("resume") else "")
    ),
    "out_of_scope": lambda p: (
        "Sorry, I can only help with tracking, delays and rescheduling deliveries."
        + (f" {next_step(p['resume'])}" if p.get("resume") else "")
    ),
    "not_understood": lambda p: (
        f"Sorry, I didn't understand that. {next_step(p.get('expected'))}"
    ),
    "empty_input": lambda p: f"Please type a message. {next_step(p.get('expected'))}",
    "restarted": lambda p: f"Starting over. {NEXT_STEP[None]}",
}


def _text(raw_value):
    """Raw NLU values can be a string or a list of candidates."""

    if isinstance(raw_value, (list, tuple)):
        return " or ".join(str(item) for item in raw_value)
    return str(raw_value)


def generate_response(action: str, payload: dict) -> str:
    """Return the reply text for one dialogue action."""

    template = TEMPLATES.get(action)
    if template is None:
        # Should not happen: tests check every dialogue action has a template.
        return "Sorry, something went wrong on my side. Please try again."
    return template(payload or {})
