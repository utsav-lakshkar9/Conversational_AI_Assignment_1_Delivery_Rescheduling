import pytest

from nlu.entity_extractor import (
    EntityExtractor,
    extract_time_slot,
    extract_tracking_id,
    normalize_time_range,
    normalize_time_token,
)

REFERENCE_DATE = "2026-12-04"


@pytest.fixture
def extractor():
    return EntityExtractor()


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Track TRK1001", "TRK1001"),
        ("Track trk1025", "TRK1025"),
        ("Shipment Trk1040", "TRK1040"),
        ("Track TRK9999", "TRK9999"),
    ],
)
def test_tracking_id_extraction(text, expected):

    result = extract_tracking_id(text)

    assert result["value"] == expected
    assert result["status"] == "valid"


@pytest.mark.parametrize(
    "text",
    [
        "Track TRK123",
        "Track TRK12345",
        "Track TRKABCD",
    ],
)
def test_invalid_tracking_id(text):

    result = extract_tracking_id(text)

    assert result["status"] == "invalid"
    assert result["value"] is None


def test_missing_tracking_id():

    result = extract_tracking_id("Where is my shipment?")

    assert result["status"] == "missing"


def test_multiple_tracking_ids():

    result = extract_tracking_id("Track TRK1001 and TRK1002")

    assert result["status"] == "ambiguous"


def test_repeated_tracking_id():

    result = extract_tracking_id("TRK1001, yes TRK1001")

    assert result["value"] == "TRK1001"
    assert result["status"] == "valid"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("morning", "10:00-12:00"),
        ("afternoon", "14:00-16:00"),
        ("evening", "16:00-18:00"),
        ("2 PM to 4 PM", "14:00-16:00"),
        ("2 to 4 PM", "14:00-16:00"),
        ("10 AM to 12 PM", "10:00-12:00"),
        ("14:00-16:00", "14:00-16:00"),
        ("4 PM - 6 PM", "16:00-18:00"),
    ],
)
def test_time_slot_extraction(text, expected):

    result = extract_time_slot(text)

    assert result["value"] == expected
    assert result["status"] == "valid"


@pytest.mark.parametrize(
    "token, expected",
    [
        ("12 AM", "00:00"),
        ("12 PM", "12:00"),
        ("2 PM", "14:00"),
        ("10 AM", "10:00"),
        ("14:30", "14:30"),
    ],
)
def test_time_token_normalization(token, expected):

    assert normalize_time_token(token) == expected


@pytest.mark.parametrize(
    "token",
    [
        "25:00",
        "14:75",
        "13 PM",
        "0 AM",
    ],
)
def test_invalid_time_token(token):

    assert normalize_time_token(token) is None


def test_invalid_time_range():

    assert (
        normalize_time_range(
            "4 PM",
            "2 PM",
        )
        is None
    )


def test_ambiguous_time_slot():

    result = extract_time_slot("Morning or evening")

    assert result["status"] == "ambiguous"


def test_ambiguous_numeric_range():

    result = extract_time_slot("Deliver from 2 to 4")

    assert result["status"] == "ambiguous"


def test_missing_time_slot():

    result = extract_time_slot("Track TRK1001")

    assert result["status"] == "missing"


def test_date_not_treated_as_time():

    result = extract_time_slot("Deliver on 2026-12-05")

    assert result["status"] == "missing"


def test_multiple_entity_extraction(extractor):

    result = extractor.extract(
        "Reschedule TRK1001 to tomorrow afternoon",
        REFERENCE_DATE,
    )

    assert result["entities"] == {
        "tracking_id": "TRK1001",
        "delivery_date": "2026-12-05",
        "time_slot": "14:00-16:00",
    }


def test_partial_entity_extraction(extractor):

    result = extractor.extract(
        "Track TRK1001",
        REFERENCE_DATE,
    )

    assert result["entities"] == {
        "tracking_id": "TRK1001",
        "delivery_date": None,
        "time_slot": None,
    }


def test_past_date_excluded(extractor):

    result = extractor.extract(
        "Deliver yesterday",
        REFERENCE_DATE,
    )

    assert result["entities"]["delivery_date"] is None

    assert result["entity_details"]["delivery_date"]["status"] == "past_date"


def test_invalid_tracking_excluded(extractor):

    result = extractor.extract(
        "Track TRK123",
        REFERENCE_DATE,
    )

    assert result["entities"]["tracking_id"] is None


def test_ambiguous_date_excluded(extractor):

    result = extractor.extract(
        "Deliver next week",
        REFERENCE_DATE,
    )

    assert result["entities"]["delivery_date"] is None

    assert result["entity_details"]["delivery_date"]["status"] == "ambiguous"


def test_empty_input(extractor):

    result = extractor.extract(
        "",
        REFERENCE_DATE,
    )

    assert all(value is None for value in result["entities"].values())


def test_invalid_input(extractor):

    with pytest.raises(TypeError):

        extractor.extract(
            None,
            REFERENCE_DATE,
        )
