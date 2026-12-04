import re
import unicodedata


def normalize_text(text: str) -> str:
    """
    Normalize raw user input while preserving
    meaningful conversational information.
    """

    if not isinstance(text, str):
        raise TypeError("Input text must be a string")

    text = unicodedata.normalize("NFKC", text)

    # Normalize apostrophes and quotation marks.
    text = text.replace("’", "'")
    text = text.replace("‘", "'")
    text = text.replace("“", '"')
    text = text.replace("”", '"')

    # Normalize dash characters.
    text = text.replace("–", "-")
    text = text.replace("—", "-")

    # Remove unnecessary whitespace.
    text = re.sub(r"\s+", " ", text).strip()

    return text


def preprocess_for_intent(text: str) -> str:
    """
    Prepare normalized text for intent classification.
    """

    text = normalize_text(text).lower()

    # Mask tracking IDs to prevent the classifier
    # from learning shipment-specific identifiers.
    text = re.sub(r"\btrk\d{4}\b", "tracking_id", text, flags=re.IGNORECASE)

    return text


def preprocess_for_entities(text: str) -> str:
    """
    Preserve original entity information for
    tracking ID, date and time extraction.
    """

    return normalize_text(text)


def main():
    examples = [
        "  Track my shipment TRK1001  ",
        "PLEASE reschedule TRK1025 to Friday",
        "Don’t change my delivery",
        "Deliver TRK1002 tomorrow 2 PM – 4 PM",
        "Actually, make it Saturday instead",
        "Yes, confirm the new slot",
        "",
    ]

    print("\n========== TEXT PREPROCESSING ==========")

    for index, text in enumerate(examples, start=1):

        print(f"\nExample {index}")
        print(f"Original : {text!r}")
        print(f"Normalized : {normalize_text(text)!r}")
        print(f"Intent input : {preprocess_for_intent(text)!r}")
        print(f"Entity input : {preprocess_for_entities(text)!r}")


if __name__ == "__main__":
    main()
