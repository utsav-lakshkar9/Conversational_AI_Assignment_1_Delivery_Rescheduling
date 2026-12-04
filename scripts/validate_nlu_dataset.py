import json
import re
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT_DIR / "data" / "nlu_examples.json"

EXPECTED_RECORDS = 500
EXPECTED_PER_INTENT = 50

EXPECTED_INTENTS = {
    "track_shipment",
    "check_delay",
    "reschedule_delivery",
    "provide_details",
    "correct_details",
    "confirm",
    "cancel",
    "out_of_scope",
    "unknown",
    "greeting",
}

ALLOWED_ENTITIES = {"tracking_id", "delivery_date", "time_slot"}

REQUIRED_FIELDS = {"id", "text", "intent", "entities", "template_group"}

results = []


def record_result(name, passed):
    results.append((name, passed))
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def validate_dataset(dataset):

    record_result("Expected record count", len(dataset) == EXPECTED_RECORDS)

    valid_schema = all(
        isinstance(record, dict)
        and REQUIRED_FIELDS.issubset(record)
        and isinstance(record["id"], str)
        and isinstance(record["text"], str)
        and isinstance(record["intent"], str)
        and isinstance(record["entities"], dict)
        and isinstance(record["template_group"], str)
        for record in dataset
    )

    record_result("Required fields and schema", valid_schema)

    if not valid_schema:
        return

    distribution = Counter(record["intent"] for record in dataset)

    record_result("All expected intents exist", set(distribution) == EXPECTED_INTENTS)

    record_result(
        "Balanced intent distribution",
        all(distribution[intent] == EXPECTED_PER_INTENT for intent in EXPECTED_INTENTS),
    )

    texts = [record["text"].strip().casefold() for record in dataset]

    record_result("No duplicate utterances", len(texts) == len(set(texts)))

    ids = [record["id"] for record in dataset]

    record_result("Unique record IDs", len(ids) == len(set(ids)))

    record_result("No empty utterances", all(texts))

    record_result(
        "Valid intent labels",
        all(record["intent"] in EXPECTED_INTENTS for record in dataset),
    )

    record_result(
        "Valid entity schema",
        all(
            set(record["entities"]).issubset(ALLOWED_ENTITIES)
            and all(
                isinstance(value, str) and value.strip()
                for value in record["entities"].values()
            )
            for record in dataset
        ),
    )

    record_result(
        "Valid tracking ID format",
        all(
            isinstance(record["entities"].get("tracking_id", ""), str)
            and (
                "tracking_id" not in record["entities"]
                or re.fullmatch(r"TRK\d{4}", record["entities"]["tracking_id"])
                is not None
            )
            for record in dataset
        ),
    )

    record_result(
        "Annotated entities present in utterances",
        all(
            isinstance(value, str) and value.casefold() in record["text"].casefold()
            for record in dataset
            for value in record["entities"].values()
        ),
    )

    record_result(
        "Template groups available for leakage prevention",
        all(
            record["template_group"].startswith(record["intent"] + "_")
            for record in dataset
        ),
    )

    print("\n========== INTENT DISTRIBUTION ==========")

    for intent, count in sorted(distribution.items()):
        print(f"{intent:25s}: {count}")


def main():
    print("\n========== DATASET VALIDATION ==========")

    record_result("Dataset file exists", DATASET_PATH.is_file())

    if not DATASET_PATH.is_file():
        raise SystemExit(1)

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        record_result("Dataset is a JSON array", False)
        raise SystemExit(1)

    validate_dataset(dataset)

    passed = sum(result for _, result in results)

    failed = len(results) - passed

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Total checks : {len(results)}")
    print(f"Passed       : {passed}")
    print(f"Failed       : {failed}")

    if failed:
        print("\nDATASET VALIDATION FAILED")
        raise SystemExit(1)

    print("\nDATASET VALIDATION SUCCESSFUL")


if __name__ == "__main__":
    main()
