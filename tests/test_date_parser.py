import pytest

from nlu.date_parser import (
    extract_date_expressions,
    normalize_date,
    parse_date_from_text,
)

REFERENCE_DATE = "2026-12-04"


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("today", "2026-12-04"),
        ("tomorrow", "2026-12-05"),
        ("day after tomorrow", "2026-12-06"),
        ("yesterday", "2026-12-03"),
        ("Monday", "2026-12-07"),
        ("next Tuesday", "2026-12-08"),
        ("Friday", "2026-12-04"),
        ("next Friday", "2026-12-11"),
        ("in 3 days", "2026-12-07"),
        ("10th December", "2026-12-10"),
        ("25/12/2026", "2026-12-25"),
        ("2026-12-31", "2026-12-31"),
        ("2027-01-01", "2027-01-01"),
    ],
)
def test_date_normalization(expression, expected):

    assert (
        normalize_date(
            expression,
            REFERENCE_DATE,
        )
        == expected
    )


def test_invalid_iso_date():

    assert (
        normalize_date(
            "2026-02-30",
            REFERENCE_DATE,
        )
        is None
    )


def test_invalid_calendar_date():

    result = parse_date_from_text(
        "Deliver on 31st February",
        REFERENCE_DATE,
    )

    assert result["status"] == "invalid"


def test_missing_date():

    result = parse_date_from_text(
        "Track TRK1001",
        REFERENCE_DATE,
    )

    assert result["status"] == "missing"
    assert result["delivery_date"] is None


def test_ambiguous_date():

    result = parse_date_from_text(
        "Deliver next week",
        REFERENCE_DATE,
    )

    assert result["status"] == "ambiguous"


def test_multiple_dates():

    result = parse_date_from_text(
        "Deliver tomorrow or Monday",
        REFERENCE_DATE,
    )

    assert result["status"] == "ambiguous"


def test_past_date():

    result = parse_date_from_text(
        "Deliver yesterday",
        REFERENCE_DATE,
    )

    assert result["status"] == "past_date"
    assert result["delivery_date"] == "2026-12-03"


def test_date_extraction():

    result = extract_date_expressions("Reschedule TRK1001 to tomorrow afternoon")

    assert result == ["tomorrow"]


def test_overlapping_date_expressions():

    result = extract_date_expressions("Deliver day after tomorrow")

    assert result == ["day after tomorrow"]


def test_valid_date_output():

    result = parse_date_from_text(
        "Deliver tomorrow",
        REFERENCE_DATE,
    )

    assert result == {
        "raw_date": "tomorrow",
        "delivery_date": "2026-12-05",
        "status": "valid",
    }


def test_empty_input():

    result = parse_date_from_text(
        "",
        REFERENCE_DATE,
    )

    assert result["status"] == "missing"


def test_invalid_input():

    with pytest.raises(TypeError):

        parse_date_from_text(
            None,
            REFERENCE_DATE,
        )


def test_leap_year():

    assert (
        normalize_date(
            "2028-02-29",
            REFERENCE_DATE,
        )
        == "2028-02-29"
    )


def test_non_leap_year():

    assert (
        normalize_date(
            "2027-02-29",
            REFERENCE_DATE,
        )
        is None
    )
