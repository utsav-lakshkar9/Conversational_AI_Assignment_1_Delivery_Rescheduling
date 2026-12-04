import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = ROOT_DIR / "data" / "nlu_examples.json"
OUTPUT_DIR = ROOT_DIR / "data" / "nlu_splits"

RANDOM_SEED = 42


def split_dataset(dataset):
    rng = random.Random(RANDOM_SEED)

    grouped = defaultdict(lambda: defaultdict(list))

    for record in dataset:
        grouped[record["intent"]][record["template_group"]].append(record)

    splits = {"train": [], "validation": [], "test": []}

    for intent, template_groups in sorted(grouped.items()):

        groups = sorted(template_groups)
        rng.shuffle(groups)

        total_groups = len(groups)

        if total_groups < 3:
            raise ValueError(f"Insufficient template groups for {intent}")

        n_validation = max(1, round(total_groups * 0.15))
        n_test = max(1, round(total_groups * 0.15))

        n_train = total_groups - n_validation - n_test

        if n_train < 1:
            raise ValueError(f"No training groups available for {intent}")

        assignments = {
            "train": groups[:n_train],
            "validation": groups[n_train : n_train + n_validation],
            "test": groups[n_train + n_validation :],
        }

        for split_name, selected_groups in assignments.items():

            for group in selected_groups:
                splits[split_name].extend(template_groups[group])

    for records in splits.values():
        rng.shuffle(records)

    return splits


def validate_splits(splits, dataset):

    group_sets = {
        name: {record["template_group"] for record in records}
        for name, records in splits.items()
    }

    expected_intents = {record["intent"] for record in dataset}

    for name, records in splits.items():

        actual_intents = {record["intent"] for record in records}

        if actual_intents != expected_intents:
            raise ValueError(f"Missing intent categories in {name}")

    names = list(splits)

    for i, first in enumerate(names):

        for second in names[i + 1 :]:

            overlap = group_sets[first] & group_sets[second]

            if overlap:
                raise ValueError(f"Template leakage: {first}, {second}")

    split_ids = [record["id"] for records in splits.values() for record in records]

    original_ids = {record["id"] for record in dataset}

    if (
        len(split_ids) != len(dataset)
        or len(set(split_ids)) != len(dataset)
        or set(split_ids) != original_ids
    ):
        raise ValueError("Dataset records lost or duplicated")

    print("[PASS] All records preserved")
    print("[PASS] No duplicate record IDs across splits")
    print("[PASS] No template group leakage")
    print("[PASS] All intents represented in every split")


def main():

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    splits = split_dataset(dataset)

    print("\n========== DATASET SPLITTING ==========")

    validate_splits(splits, dataset)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, records in splits.items():

        output_path = OUTPUT_DIR / f"{name}.json"

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(records, file, indent=2, ensure_ascii=False)

        print(f"\n{name.upper()} DATASET")
        print(f"Records: {len(records)}")
        print(f"Percentage: {len(records) / len(dataset):.2%}")

        distribution = Counter(record["intent"] for record in records)

        for intent, count in sorted(distribution.items()):
            print(f"{intent:25s}: {count}")

        print(f"Saved to: {output_path}")

    print("\nDATASET SPLITTING SUCCESSFUL")


if __name__ == "__main__":
    main()
