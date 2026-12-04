import json

import numpy as np
import pytest
from sklearn.pipeline import Pipeline

import nlu.intent_classifier as ic


class MockProbabilityModel:
    """Provide deterministic probabilities for testing."""

    classes_ = np.array(["track_shipment", "unknown"])

    def predict_proba(self, texts):

        return np.array(
            [
                [0.90, 0.10] if "track" in text.lower() else [0.55, 0.45]
                for text in texts
            ]
        )


@pytest.fixture
def isolated_training_environment(
    tmp_path,
    monkeypatch,
):
    """Prevent tests from overwriting production artifacts."""

    data_dir = tmp_path / "data"
    model_dir = tmp_path / "models"
    results_dir = tmp_path / "results"

    data_dir.mkdir()

    train_records = [
        {
            "text": "Track my shipment",
            "intent": "track_shipment",
        },
        {
            "text": "Where is my package",
            "intent": "track_shipment",
        },
        {
            "text": "Track my parcel",
            "intent": "track_shipment",
        },
        {
            "text": "Check shipment tracking",
            "intent": "track_shipment",
        },
        {
            "text": "Hello there",
            "intent": "greeting",
        },
        {
            "text": "Hi there",
            "intent": "greeting",
        },
        {
            "text": "Good morning",
            "intent": "greeting",
        },
        {
            "text": "Hey hello",
            "intent": "greeting",
        },
    ]

    validation_records = [
        {
            "text": "Track shipment please",
            "intent": "track_shipment",
        },
        {
            "text": "Where is my parcel",
            "intent": "track_shipment",
        },
        {
            "text": "Hello",
            "intent": "greeting",
        },
        {
            "text": "Hey there",
            "intent": "greeting",
        },
    ]

    for split, records in [
        ("train", train_records),
        ("validation", validation_records),
    ]:

        path = data_dir / f"{split}.json"

        path.write_text(
            json.dumps(records),
            encoding="utf-8",
        )

    monkeypatch.setattr(ic, "DATA_DIR", data_dir)
    monkeypatch.setattr(ic, "MODEL_DIR", model_dir)
    monkeypatch.setattr(ic, "RESULTS_DIR", results_dir)

    monkeypatch.setattr(
        ic,
        "MODEL_PATH",
        model_dir / "intent_classifier.joblib",
    )

    monkeypatch.setattr(
        ic,
        "METADATA_PATH",
        model_dir / "intent_metadata.json",
    )

    return {
        "data_dir": data_dir,
        "model_dir": model_dir,
        "results_dir": results_dir,
    }


def test_load_training_dataset(
    isolated_training_environment,
):

    texts, labels = ic.load_dataset("train")

    assert len(texts) == 8
    assert len(labels) == 8

    assert set(labels) == {
        "track_shipment",
        "greeting",
    }


def test_load_validation_dataset(
    isolated_training_environment,
):

    texts, labels = ic.load_dataset("validation")

    assert len(texts) == 4
    assert len(labels) == 4


def test_missing_dataset(
    isolated_training_environment,
):

    with pytest.raises(FileNotFoundError):

        ic.load_dataset("nonexistent")


def test_feature_union_configuration():

    features = ic.build_features()

    transformers = dict(features.transformer_list)

    assert "word_tfidf" in transformers
    assert "char_tfidf" in transformers

    assert transformers["word_tfidf"].ngram_range == (1, 2)

    assert transformers["char_tfidf"].ngram_range == (3, 5)


def test_feature_transformation():

    features = ic.build_features()

    matrix = features.fit_transform(
        [
            "Track shipment TRK1001",
            "Hello there",
        ]
    )

    assert matrix.shape[0] == 2
    assert matrix.shape[1] > 0


def test_candidate_models():

    candidates = ic.get_candidate_models()

    assert set(candidates) == {
        "Multinomial Naive Bayes",
        "Logistic Regression",
    }

    assert all(isinstance(model, Pipeline) for model in candidates.values())


def test_threshold_accepts_confident_prediction():

    predictions, confidence = ic.predict_with_threshold(
        MockProbabilityModel(),
        ["Track my parcel"],
        threshold=0.60,
    )

    assert predictions == ["track_shipment"]
    assert confidence[0] == pytest.approx(0.90)


def test_threshold_rejects_uncertain_prediction():

    predictions, confidence = ic.predict_with_threshold(
        MockProbabilityModel(),
        ["Something"],
        threshold=0.60,
    )

    assert predictions == ["unknown"]
    assert confidence[0] == pytest.approx(0.55)


def test_threshold_boundary():

    predictions, _ = ic.predict_with_threshold(
        MockProbabilityModel(),
        ["Something"],
        threshold=0.55,
    )

    assert predictions == ["track_shipment"]


def test_threshold_tuning():

    threshold, results = ic.tune_threshold(
        MockProbabilityModel(),
        ["Track parcel", "Something"],
        ["track_shipment", "unknown"],
    )

    assert threshold == pytest.approx(0.60)

    assert len(results) == len(ic.CONFIDENCE_THRESHOLDS)

    assert max(row["macro_f1"] for row in results) == pytest.approx(1.0)


def test_threshold_tie_breaking():

    threshold, _ = ic.tune_threshold(
        MockProbabilityModel(),
        ["Track parcel"],
        ["track_shipment"],
    )

    assert threshold == 0.0


def test_model_evaluation():

    metrics = ic.evaluate_model(
        MockProbabilityModel(),
        ["Track parcel", "Something"],
        ["track_shipment", "unknown"],
        threshold=0.60,
    )

    assert metrics["accuracy"] == 1.0
    assert metrics["macro_f1"] == 1.0
    assert metrics["weighted_f1"] == 1.0

    assert metrics["mean_confidence"] == (pytest.approx(0.725))

    assert "classification_report" in metrics


def test_save_json_creates_directory(tmp_path):

    path = tmp_path / "nested" / "report.json"

    ic.save_json(
        {"accuracy": 0.90},
        path,
    )

    assert path.is_file()

    assert json.loads(path.read_text(encoding="utf-8")) == {"accuracy": 0.90}


def test_missing_model_error(tmp_path):

    with pytest.raises(
        FileNotFoundError,
        match="Trained model not found",
    ):

        ic.IntentClassifier(
            model_path=tmp_path / "missing.joblib",
            metadata_path=tmp_path / "metadata.json",
        )


def test_complete_training_lifecycle(
    isolated_training_environment,
):

    model, metadata = ic.train_models()

    assert model is not None

    assert metadata["selected_model"] in {
        "Multinomial Naive Bayes",
        "Logistic Regression",
    }

    assert metadata["training_records"] == 8
    assert metadata["validation_records"] == 4

    assert 0 <= metadata["validation_macro_f1"] <= 1

    assert ic.MODEL_PATH.is_file()
    assert ic.METADATA_PATH.is_file()

    comparison_path = ic.RESULTS_DIR / "model_comparison.json"

    assert comparison_path.is_file()

    comparison = json.loads(comparison_path.read_text(encoding="utf-8"))

    assert len(comparison) == 2

    classifier = ic.IntentClassifier(
        model_path=ic.MODEL_PATH,
        metadata_path=ic.METADATA_PATH,
    )

    result = classifier.predict("Track my parcel")

    assert result["intent"] in {
        "track_shipment",
        "greeting",
        "unknown",
    }

    assert 0 <= result["confidence"] <= 1

    assert classifier.predict("") == {
        "intent": "unknown",
        "confidence": 0.0,
    }


def test_missing_metadata_error(
    isolated_training_environment,
):

    ic.train_models()

    with pytest.raises(FileNotFoundError):

        ic.IntentClassifier(
            model_path=ic.MODEL_PATH,
            metadata_path=(ic.MODEL_DIR / "missing.json"),
        )
