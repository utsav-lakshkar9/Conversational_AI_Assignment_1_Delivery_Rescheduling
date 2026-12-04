import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline

from nlu.preprocessing import preprocess_for_intent

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data" / "nlu_splits"
MODEL_DIR = ROOT_DIR / "models" / "nlu"
RESULTS_DIR = ROOT_DIR / "evaluation" / "nlu_results"

MODEL_PATH = MODEL_DIR / "intent_classifier.joblib"
METADATA_PATH = MODEL_DIR / "intent_metadata.json"

RANDOM_SEED = 42

CONFIDENCE_THRESHOLDS = [
    0.0,
    0.20,
    0.25,
    0.30,
    0.35,
    0.40,
    0.45,
    0.50,
    0.55,
    0.60,
]


def load_dataset(split):
    """Load a dataset split and return texts and labels."""

    path = DATA_DIR / f"{split}.json"

    with path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    texts = [record["text"] for record in records]
    labels = [record["intent"] for record in records]

    return texts, labels


def build_features():
    """Combine word and character TF-IDF features."""

    return FeatureUnion(
        [
            (
                "word_tfidf",
                TfidfVectorizer(
                    preprocessor=preprocess_for_intent,
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    min_df=1,
                ),
            ),
            (
                "char_tfidf",
                TfidfVectorizer(
                    preprocessor=preprocess_for_intent,
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    sublinear_tf=True,
                    min_df=1,
                ),
            ),
        ]
    )


def build_model(classifier):
    """Build a complete intent classification pipeline."""

    return Pipeline(
        [
            ("features", build_features()),
            ("classifier", classifier),
        ]
    )


def get_candidate_models():
    """Return candidate classification algorithms."""

    return {
        "Multinomial Naive Bayes": build_model(MultinomialNB(alpha=0.5)),
        "Logistic Regression": build_model(
            LogisticRegression(
                max_iter=2000,
                C=5.0,
                random_state=RANDOM_SEED,
                class_weight="balanced",
            )
        ),
    }


def predict_with_threshold(model, texts, threshold):
    """Apply a confidence-based unknown intent fallback."""

    probabilities = model.predict_proba(texts)

    best_indices = np.argmax(probabilities, axis=1)

    predictions = model.classes_[best_indices]

    confidences = probabilities[np.arange(len(texts)), best_indices]

    final_predictions = [
        str(intent) if confidence >= threshold else "unknown"
        for intent, confidence in zip(predictions, confidences)
    ]

    return final_predictions, confidences


def tune_threshold(model, texts, labels):
    """Select the confidence threshold using validation data."""

    results = []

    for threshold in CONFIDENCE_THRESHOLDS:

        predictions, _ = predict_with_threshold(model, texts, threshold)

        macro_f1 = f1_score(
            labels,
            predictions,
            average="macro",
            zero_division=0,
        )

        results.append(
            {
                "threshold": threshold,
                "macro_f1": float(macro_f1),
            }
        )

    best = max(
        results,
        key=lambda result: (
            result["macro_f1"],
            -result["threshold"],
        ),
    )

    return best["threshold"], results


def evaluate_model(model, texts, labels, threshold):
    """Evaluate classification performance."""

    predictions, confidences = predict_with_threshold(model, texts, threshold)

    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_f1": float(
            f1_score(
                labels,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "weighted_f1": float(
            f1_score(
                labels,
                predictions,
                average="weighted",
                zero_division=0,
            )
        ),
        "mean_confidence": float(np.mean(confidences)),
        "classification_report": classification_report(
            labels,
            predictions,
            output_dict=True,
            zero_division=0,
        ),
    }


def save_json(data, path):
    """Save evaluation results as JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def train_models():
    """Train and select the best intent classifier."""

    x_train, y_train = load_dataset("train")

    x_validation, y_validation = load_dataset("validation")

    print("\n========== INTENT CLASSIFICATION ==========")
    print(f"Training records: {len(x_train)}")
    print(f"Validation records: {len(x_validation)}")

    candidates = get_candidate_models()

    comparison = {}

    best_model = None
    best_name = None
    best_threshold = None
    best_score = -1.0

    for name, model in candidates.items():

        print(f"\nTraining: {name}")

        model.fit(x_train, y_train)

        threshold, threshold_results = tune_threshold(
            model,
            x_validation,
            y_validation,
        )

        metrics = evaluate_model(
            model,
            x_validation,
            y_validation,
            threshold,
        )

        comparison[name] = {
            "threshold": threshold,
            "metrics": metrics,
            "threshold_results": threshold_results,
        }

        print(f"Validation accuracy: " f"{metrics['accuracy']:.4f}")

        print(f"Validation macro F1: " f"{metrics['macro_f1']:.4f}")

        print(f"Selected confidence threshold: " f"{threshold:.2f}")

        if metrics["macro_f1"] > best_score:

            best_score = metrics["macro_f1"]
            best_model = model
            best_name = name
            best_threshold = threshold

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(best_model, MODEL_PATH)

    metadata = {
        "selected_model": best_name,
        "confidence_threshold": best_threshold,
        "validation_macro_f1": best_score,
        "training_records": len(x_train),
        "validation_records": len(x_validation),
        "random_seed": RANDOM_SEED,
        "classes": [str(label) for label in best_model.classes_],
    }

    save_json(metadata, METADATA_PATH)

    save_json(
        comparison,
        RESULTS_DIR / "model_comparison.json",
    )

    print("\n========== MODEL SELECTION ==========")
    print(f"Selected model: {best_name}")
    print(f"Validation macro F1: {best_score:.4f}")
    print(f"Confidence threshold: {best_threshold:.2f}")

    print(f"\nModel saved to: {MODEL_PATH}")
    print(f"Metadata saved to: {METADATA_PATH}")

    print("\nMODEL TRAINING SUCCESSFUL")

    return best_model, metadata


class IntentClassifier:
    """Load the trained model and classify user utterances."""

    def __init__(
        self,
        model_path=MODEL_PATH,
        metadata_path=METADATA_PATH,
    ):

        if not model_path.is_file():
            raise FileNotFoundError(
                "Trained model not found. " "Run python -m nlu.intent_classifier first."
            )

        self.model = joblib.load(model_path)

        with metadata_path.open("r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        self.threshold = self.metadata["confidence_threshold"]

    def predict(self, text):
        """Return predicted intent and model confidence."""

        normalized = preprocess_for_intent(text)

        if not normalized:
            return {
                "intent": "unknown",
                "confidence": 0.0,
            }

        predictions, confidences = predict_with_threshold(
            self.model,
            [text],
            self.threshold,
        )

        return {
            "intent": predictions[0],
            "confidence": round(float(confidences[0]), 4),
        }


def main():

    train_models()

    classifier = IntentClassifier()

    examples = [
        "Where is my parcel TRK1001?",
        "Why is my shipment late?",
        "Reschedule TRK1025 to Friday afternoon",
        "Actually make it Monday",
        "Yes, please confirm",
        "Do not proceed",
        "My tracking number is TRK1040",
        "Hello there",
        "Tell me a joke",
        "",
    ]

    print("\n========== SAMPLE PREDICTIONS ==========")

    for text in examples:

        result = classifier.predict(text)

        print(f"\nInput: {text!r}")
        print(f"Intent: {result['intent']}")
        print(f"Confidence: {result['confidence']:.4f}")


if __name__ == "__main__":
    main()
