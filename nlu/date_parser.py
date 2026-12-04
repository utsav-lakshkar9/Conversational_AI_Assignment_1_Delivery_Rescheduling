import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import dateparser

from nlu.preprocessing import normalize_text

TIMEZONE = "Asia/Kolkata"

WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

MONTHS = (
    r"january|february|march|april|may|june|"
    r"july|august|september|october|november|december|"
    r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)

DATE_PATTERNS = [
    r"\bday after tomorrow\b",
    r"\btomorrow\b",
    r"\byesterday\b",
    r"\btoday\b",
    r"\bnext week\b",
    r"\bnext month\b",
    r"\b(?:this|next|last)\s+weekend\b",
    r"\b(?:in\s+)?\d+\s+days?\s+from now\b",
    r"\bin\s+\d+\s+days?\b",
    (
        r"\b(?:next\s+|this\s+|last\s+)?"
        r"(?:monday|tuesday|wednesday|thursday|"
        r"friday|saturday|sunday)\b"
    ),
    r"(?<![\d:])\d{4}-\d{1,2}-\d{1,2}(?![\d:])",
    r"(?<![\d:])\d{1,2}/\d{1,2}(?:/\d{2,4})?(?![\d:])",
    r"(?<![\d:/-])\d{1,2}-\d{1,2}-\d{2,4}(?![\d:/-])",
    (
        rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+"
        rf"(?:of\s+)?(?:{MONTHS})"
        rf"(?:\s+\d{{4}})?\b"
    ),
    (rf"\b(?:{MONTHS})\s+" rf"\d{{1,2}}(?:st|nd|rd|th)?" rf"(?:,?\s+\d{{4}})?\b"),
]

AMBIGUOUS_EXPRESSIONS = {
    "next week",
    "next month",
    "this weekend",
    "next weekend",
    "last weekend",
}


def get_reference_date(reference_date=None):
    """Return the reference date for relative parsing."""

    if reference_date is None:
        return datetime.now(ZoneInfo(TIMEZONE)).date()

    if isinstance(reference_date, datetime):
        return reference_date.date()

    if isinstance(reference_date, date):
        return reference_date

    if isinstance(reference_date, str):
        return date.fromisoformat(reference_date)

    raise TypeError("Invalid reference date type")


def extract_date_expressions(text):
    """Extract supported date expressions from text."""

    text = normalize_text(text)

    matches = []
    occupied = []

    for pattern in DATE_PATTERNS:

        for match in re.finditer(pattern, text, flags=re.IGNORECASE):

            start, end = match.span()

            overlaps = any(
                start < existing_end and end > existing_start
                for existing_start, existing_end in occupied
            )

            if overlaps:
                continue

            matches.append((start, match.group()))

            occupied.append((start, end))

    matches.sort(key=lambda item: item[0])

    return [expression for _, expression in matches]


def parse_weekday(expression, reference):
    """Resolve weekday expressions deterministically."""

    parts = expression.split()

    weekday = parts[-1]

    if weekday not in WEEKDAYS:
        return None

    target = WEEKDAYS[weekday]

    days_ahead = (target - reference.weekday()) % 7

    if expression.startswith("last "):

        days_back = (reference.weekday() - target) % 7

        return reference - timedelta(days=days_back or 7)

    if expression.startswith("next "):
        days_ahead = days_ahead or 7

    return reference + timedelta(days=days_ahead)


def normalize_date(expression, reference_date=None):
    """Convert a date expression into ISO date format."""

    if expression is None:
        return None

    expression = normalize_text(expression).lower()

    if not expression:
        return None

    reference = get_reference_date(reference_date)

    if expression in AMBIGUOUS_EXPRESSIONS:
        return None

    relative_dates = {
        "today": 0,
        "tomorrow": 1,
        "day after tomorrow": 2,
        "yesterday": -1,
    }

    if expression in relative_dates:

        result = reference + timedelta(days=relative_dates[expression])

        return result.isoformat()

    relative_days = re.fullmatch(
        r"(?:in\s+)?(\d+)\s+days?" r"(?:\s+from now)?",
        expression,
    )

    if relative_days:

        try:
            result = reference + timedelta(days=int(relative_days.group(1)))
            return result.isoformat()

        except OverflowError:
            return None

    weekday_date = parse_weekday(expression, reference)

    if weekday_date is not None:
        return weekday_date.isoformat()

    # Validate explicit ISO dates.
    if re.fullmatch(
        r"\d{4}-\d{1,2}-\d{1,2}",
        expression,
    ):

        try:
            year, month, day = map(int, expression.split("-"))

            return date(year, month, day).isoformat()

        except ValueError:
            return None

    # Normalize ordinal suffixes.
    expression = re.sub(
        r"(\d+)(st|nd|rd|th)\b",
        r"\1",
        expression,
    )

    parsed = dateparser.parse(
        expression,
        languages=["en"],
        settings={
            "DATE_ORDER": "DMY",
            "PREFER_LOCALE_DATE_ORDER": False,
            "PREFER_DATES_FROM": "future",
            "RELATIVE_BASE": datetime.combine(
                reference,
                datetime.min.time(),
            ),
        },
    )

    if parsed is None:
        return None

    return parsed.date().isoformat()


def parse_date_from_text(text, reference_date=None):
    """Extract and normalize dates from a user utterance."""

    expressions = extract_date_expressions(text)

    if not expressions:

        return {
            "raw_date": None,
            "delivery_date": None,
            "status": "missing",
        }

    if len(expressions) > 1:

        return {
            "raw_date": expressions,
            "delivery_date": None,
            "status": "ambiguous",
        }

    expression = expressions[0]

    if expression.lower() in AMBIGUOUS_EXPRESSIONS:

        return {
            "raw_date": expression,
            "delivery_date": None,
            "status": "ambiguous",
        }

    normalized = normalize_date(
        expression,
        reference_date,
    )

    if normalized is None:

        return {
            "raw_date": expression,
            "delivery_date": None,
            "status": "invalid",
        }

    reference = get_reference_date(reference_date)

    parsed_date = date.fromisoformat(normalized)

    status = "past_date" if parsed_date < reference else "valid"

    return {
        "raw_date": expression,
        "delivery_date": normalized,
        "status": status,
    }


def main():

    reference = "2026-12-04"

    examples = [
        "Deliver tomorrow",
        "Reschedule to day after tomorrow",
        "Move my delivery to Monday",
        "Deliver next Tuesday",
        "Deliver on 10th December",
        "Change delivery to 25/12/2026",
        "Reschedule to 2026-12-31",
        "Deliver in 3 days",
        "Deliver next week",
        "Deliver on 31st February",
        "Deliver yesterday",
        "Deliver tomorrow or Monday",
        "Track my shipment TRK1001",
    ]

    print("\n========== DATE PARSING ==========")
    print(f"Reference date: {reference}")

    for text in examples:

        result = parse_date_from_text(
            text,
            reference_date=reference,
        )

        print(f"\nInput: {text}")
        print(f"Raw date: {result['raw_date']}")
        print(f"Normalized: {result['delivery_date']}")
        print(f"Status: {result['status']}")


if __name__ == "__main__":
    main()
