import re

from nlu.date_parser import parse_date_from_text
from nlu.preprocessing import preprocess_for_entities

TIME_SLOT_MAPPING = {
    "morning": "10:00-12:00",
    "afternoon": "14:00-16:00",
    "evening": "16:00-18:00",
}

TRACKING_ID_PATTERN = r"\bTRK\d{4}\b"

TRACKING_CANDIDATE_PATTERN = r"\bTRK[\s-]*[A-Z0-9]+\b"

TIME_TOKEN = r"\d{1,2}(?::\d{2})?\s*(?:am|pm)?"

TIME_RANGE_PATTERN = (
    rf"\b(?:between\s+)?({TIME_TOKEN})"
    rf"\s*(?:to|-|until|and)\s*"
    rf"({TIME_TOKEN})\b"
)


def entity_result(raw_value, value, status):
    """Create a standardized entity extraction result."""

    return {
        "raw_value": raw_value,
        "value": value,
        "status": status,
    }


def extract_tracking_id(text):
    """Extract and validate shipment tracking IDs."""

    text = preprocess_for_entities(text)

    candidates = re.findall(
        TRACKING_CANDIDATE_PATTERN,
        text,
        flags=re.IGNORECASE,
    )

    if not candidates:
        return entity_result(None, None, "missing")

    unique_candidates = list(
        dict.fromkeys(candidate.upper() for candidate in candidates)
    )

    if len(unique_candidates) > 1:
        return entity_result(
            unique_candidates,
            None,
            "ambiguous",
        )

    candidate = unique_candidates[0]

    if not re.fullmatch(
        TRACKING_ID_PATTERN,
        candidate,
    ):
        return entity_result(
            candidate,
            None,
            "invalid",
        )

    return entity_result(
        candidate,
        candidate,
        "valid",
    )


def normalize_time_token(token):
    """Convert a time expression into HH:MM format."""

    token = token.strip().lower()

    match = re.fullmatch(
        r"(\d{1,2})(?::(\d{2}))?" r"\s*(am|pm)?",
        token,
    )

    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    period = match.group(3)

    if not 0 <= minute <= 59:
        return None

    if period:

        if not 1 <= hour <= 12:
            return None

        if period == "am":
            hour = hour % 12

        elif period == "pm":
            hour = (hour % 12) + 12

    elif not 0 <= hour <= 23:
        return None

    return f"{hour:02d}:{minute:02d}"


def normalize_time_range(start, end):
    """Normalize and validate a delivery time range."""

    start = start.strip().lower()
    end = end.strip().lower()

    start_period = re.search(r"(am|pm)$", start)

    end_period = re.search(r"(am|pm)$", end)

    # Infer a shared AM/PM marker where appropriate.
    if not start_period and end_period:

        start += f" {end_period.group(1)}"

    elif start_period and not end_period:

        end += f" {start_period.group(1)}"

    normalized_start = normalize_time_token(start)
    normalized_end = normalize_time_token(end)

    if not normalized_start or not normalized_end:
        return None

    if normalized_start >= normalized_end:
        return None

    return f"{normalized_start}-{normalized_end}"


def extract_time_slot(text):
    """Extract named or explicit delivery time slots."""

    text = preprocess_for_entities(text).lower()

    # A standalone greeting is not a delivery preference.
    if re.fullmatch(
        r"(?:good morning|good afternoon|good evening)[.!?]*",
        text,
    ):
        return entity_result(None, None, "missing")

    candidates = []

    occupied = []

    # Extract explicit time ranges.
    for match in re.finditer(
        TIME_RANGE_PATTERN,
        text,
        flags=re.IGNORECASE,
    ):

        start_token = match.group(1)
        end_token = match.group(2)
        # Interpret "and" as a range only when introduced by "between".
        if re.search(r"\band\b", match.group()) and not match.group().startswith(
            "between "
        ):
            continue

        # Avoid treating date fragments as time ranges.
        start_index, end_index = match.span()

        if start_index > 0 and text[start_index - 1] in "-/:":
            continue

        if end_index < len(text) and text[end_index] in "-/:":
            continue

        # Bare numbers without time markers
        # require clarification.
        if not re.search(
            r":|am|pm",
            match.group(),
        ):
            candidates.append(
                entity_result(
                    match.group(),
                    None,
                    "ambiguous",
                )
            )
        else:
            normalized = normalize_time_range(
                start_token,
                end_token,
            )

            candidates.append(
                entity_result(
                    match.group(),
                    normalized,
                    "valid" if normalized else "invalid",
                )
            )

        occupied.append(match.span())

    # Extract named delivery slots.
    for name, normalized in TIME_SLOT_MAPPING.items():

        for match in re.finditer(
            rf"\b{name}\b",
            text,
        ):

            start_index, end_index = match.span()

            overlaps = any(
                start_index < existing_end and end_index > existing_start
                for existing_start, existing_end in occupied
            )

            if overlaps:
                continue

            candidates.append(
                entity_result(
                    match.group(),
                    normalized,
                    "valid",
                )
            )

    if not candidates:
        return entity_result(
            None,
            None,
            "missing",
        )

    if len(candidates) == 1:
        return candidates[0]

    values = {candidate["value"] for candidate in candidates}

    if (
        len(values) == 1
        and None not in values
        and all(candidate["status"] == "valid" for candidate in candidates)
    ):
        return candidates[0]

    return entity_result(
        [candidate["raw_value"] for candidate in candidates],
        None,
        "ambiguous",
    )


class EntityExtractor:
    """Extract all supported delivery entities."""

    def extract(self, text, reference_date=None):

        text = preprocess_for_entities(text)

        tracking = extract_tracking_id(text)

        date_result = parse_date_from_text(
            text,
            reference_date=reference_date,
        )

        time_slot = extract_time_slot(text)

        details = {
            "tracking_id": tracking,
            "delivery_date": entity_result(
                date_result["raw_date"],
                date_result["delivery_date"],
                date_result["status"],
            ),
            "time_slot": time_slot,
        }

        entities = {
            name: (result["value"] if result["status"] == "valid" else None)
            for name, result in details.items()
        }

        return {
            "entities": entities,
            "entity_details": details,
        }


def main():

    extractor = EntityExtractor()

    reference_date = "2026-12-04"

    examples = [
        "Track TRK1001",
        "Reschedule TRK1001 to tomorrow afternoon",
        "Deliver TRK1002 on Monday 2 PM to 4 PM",
        "Actually make it Friday morning",
        "My tracking ID is trk1025",
        "Track TRK123",
        "Track TRK1001 and TRK1002",
        "Deliver next week",
        "Deliver yesterday",
        "Deliver tomorrow or Monday",
        "Deliver from 14:00-16:00",
        "Deliver in the morning or evening",
        "Deliver from 4 PM to 2 PM",
        "Hello",
    ]

    print("\n========== ENTITY EXTRACTION ==========")
    print(f"Reference date: {reference_date}")

    for text in examples:

        result = extractor.extract(
            text,
            reference_date=reference_date,
        )

        print(f"\nInput: {text}")
        print(f"Entities: {result['entities']}")

        for name, details in result["entity_details"].items():

            print(
                f"  {name}: "
                f"raw={details['raw_value']!r}, "
                f"status={details['status']}"
            )


if __name__ == "__main__":
    main()
