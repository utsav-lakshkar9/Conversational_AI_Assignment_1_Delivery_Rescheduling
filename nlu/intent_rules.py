import re

from nlu.preprocessing import normalize_text


def detect_rule_intent(text, entity_details=None):
    """Detect explicit intents using conservative rules."""

    text = normalize_text(text).lower()
    text = text.strip(" .!?")

    if not text:
        return "unknown"

    # Explicit cancellation or rejection.
    cancellation_patterns = [
        r"(?:no|no thanks|cancel|stop|never mind|forget it)",
        r"(?:please )?do not (?:proceed|confirm|book it)",
        r"(?:please )?don't (?:proceed|confirm|book it)",
        r"(?:please )?cancel (?:it|my request|the changes)",
        r"keep the original delivery",
        r"leave it as it is",
        r"i don't want to reschedule",
        r"i decline",
    ]

    for pattern in cancellation_patterns:
        if re.fullmatch(pattern, text):
            return "cancel"

    # Explicit confirmation only.
    confirmation_patterns = [
        r"(?:yes|yes please|confirm|go ahead|proceed)",
        r"(?:please )?(?:confirm|proceed|finalize it)",
        r"yes,?\s*(?:please )?(?:confirm|do it|go ahead)",
        r"(?:please )?confirm (?:the slot|the delivery)",
        r"(?:book it|sounds good|that works)",
        r"(?:i agree|i accept|i approve)",
        r"lock in the slot",
    ]

    for pattern in confirmation_patterns:
        if re.fullmatch(pattern, text):
            return "confirm"

    # Explicit greetings.
    if re.fullmatch(
        r"(?:hello|hi|hey|good morning|"
        r"good afternoon|good evening|"
        r"hi there|hello there|hey there)",
        text,
    ):
        return "greeting"

    # Explicit corrections.
    correction_patterns = [
        r"^actually\b",
        r"^correction\b",
        r"^i meant\b",
        r"^instead\b",
        r"^sorry,?\s+the correct\b",
        r"^change that to\b",
        r"^switch the slot to\b",
        r"^i changed my mind\b",
        r"^yes,?\s+but\b.*\b(?:make|change|move|instead)\b",
    ]

    for pattern in correction_patterns:
        if re.search(pattern, text):
            return "correct_details"

    # Recognize negated arrival as a delay query,
    # before applying the general negation guard.
    if (
        re.search(r"\bwhy\b", text)
        and re.search(
            r"\b(?:shipment|parcel|package|delivery|trk\d+)\b",
            text,
        )
        and re.search(
            r"\b(?:not arrived|not delivered|"
            r"not been delivered|not received|"
            r"hasn't arrived|hasn't been delivered|"
            r"haven't received|yet to arrive)\b",
            text,
        )
    ):
        return "check_delay"

    # Avoid overriding other negated requests.
    if re.search(
        r"\b(?:not|don't|never|cannot|can't)\b",
        text,
    ):
        return None

    # Explicit delay queries.
    if re.search(
        r"\bwhy\b.*\b(?:delay(?:ed)?|late|taking so long)\b",
        text,
    ):
        return "check_delay"

    if re.search(
        r"\b(?:explain|reason for|caused)\b.*\bdelay\b",
        text,
    ):
        return "check_delay"

    # Explicit rescheduling requests.
    if re.search(
        r"\b(?:reschedule|postpone|rebook)\b",
        text,
    ):
        return "reschedule_delivery"

    if re.search(
        r"\b(?:change|move)\b.*\bdelivery\b",
        text,
    ):
        return "reschedule_delivery"

    if re.search(
        r"^(?:please\s+)?deliver\b",
        text,
    ):
        return "reschedule_delivery"

    # Explicit tracking requests.
    if re.search(
        r"^(?:please\s+)?track\b",
        text,
    ):
        return "track_shipment"

    if re.search(
        r"\bwhere is\b.*\b(?:parcel|package|shipment)\b",
        text,
    ):
        return "track_shipment"

    # Indirect tracking questions.
    if re.search(
        r"\bwhere\b.*\b(?:parcel|package|shipment)\b"
        r".*\b(?:is|currently|right now)\b",
        text,
    ):
        return "track_shipment"

    if re.search(
        r"\b(?:tracking status|delivery status)\b",
        text,
    ):
        return "track_shipment"

    # Standalone tracking IDs.
    if re.fullmatch(
        r"trk[a-z0-9]+",
        text,
    ):
        return "provide_details"

    if re.search(
        r"^(?:my|the|here is my)\s+"
        r"(?:tracking id|tracking number|shipment number)\b",
        text,
    ):
        return "provide_details"

    # Standalone date or time expressions.
    if entity_details:

        raw_values = [
            details["raw_value"]
            for details in entity_details.values()
            if details["status"] != "missing"
        ]

        if len(raw_values) == 1:

            raw = raw_values[0]

            if isinstance(raw, str):
                if text == raw.lower():
                    return "provide_details"

    # No confident rule match: use the ML classifier.
    return None
