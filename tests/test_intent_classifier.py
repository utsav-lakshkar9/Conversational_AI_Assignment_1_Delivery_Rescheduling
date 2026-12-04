import pytest

from nlu.intent_classifier import (
    IntentClassifier,
    build_features,
    get_candidate_models,
    load_dataset,
    predict_with_threshold,
)


@pytest.fixture(scope="module")
def classifier():
    return IntentClassifier()


def test_training_dataset():
    texts, labels = load_dataset("train")

    assert len(texts) > 0
    assert len(texts) == len(labels)
    assert len(set(labels)) == 10


def test_validation_dataset():
    texts, labels = load_dataset("validation")

    assert len(texts) > 0
    assert len(texts) == len(labels)
    assert len(set(labels)) == 10


def test_feature_extraction():
    features = build_features()

    matrix = features.fit_transform(
        [
            "Track TRK1001",
            "Reschedule TRK1002",
        ]
    )

    assert matrix.shape[0] == 2
    assert matrix.shape[1] > 0


def test_candidate_models():
    models = get_candidate_models()

    assert "Multinomial Naive Bayes" in models
    assert "Logistic Regression" in models


def test_model_loading(classifier):
    assert classifier.model is not None


def test_prediction_schema(classifier):
    result = classifier.predict("Track my parcel TRK1001")

    assert "intent" in result
    assert "confidence" in result


def test_valid_intent(classifier):
    result = classifier.predict("Reschedule my delivery")

    assert result["intent"] in classifier.metadata["classes"]


def test_confidence_range(classifier):
    result = classifier.predict("Where is my parcel?")

    assert 0.0 <= result["confidence"] <= 1.0


def test_empty_input(classifier):
    result = classifier.predict("")

    assert result["intent"] == "unknown"
    assert result["confidence"] == 0.0


def test_whitespace_input(classifier):
    result = classifier.predict("   ")

    assert result["intent"] == "unknown"


def test_invalid_input(classifier):
    with pytest.raises(TypeError):
        classifier.predict(None)


def test_prediction_consistency(classifier):
    first = classifier.predict("Track TRK1001")
    second = classifier.predict("Track TRK1001")

    assert first == second


def test_confidence_fallback(classifier):
    predictions, _ = predict_with_threshold(
        classifier.model,
        ["Track my parcel"],
        threshold=1.0,
    )

    assert predictions[0] == "unknown"
