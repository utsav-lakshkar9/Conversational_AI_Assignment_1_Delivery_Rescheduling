import json
from functools import lru_cache

from nlu.entity_extractor import EntityExtractor
from nlu.intent_classifier import IntentClassifier
from nlu.intent_rules import detect_rule_intent
from nlu.preprocessing import normalize_text


class NLUPipeline:
    """Unified hybrid natural language understanding pipeline."""

    def __init__(self, classifier=None, extractor=None):

        self.classifier = classifier if classifier is not None else IntentClassifier()

        self.extractor = extractor if extractor is not None else EntityExtractor()

    def parse(self, text, reference_date=None):
        """Extract intent, entities and diagnostic information."""

        normalized_text = normalize_text(text)

        entity_result = self.extractor.extract(
            normalized_text,
            reference_date=reference_date,
        )

        ml_result = self.classifier.predict(normalized_text)

        rule_intent = detect_rule_intent(
            normalized_text,
            entity_result["entity_details"],
        )

        if rule_intent is not None:
            final_intent = rule_intent
            intent_source = "rule"

        elif ml_result["intent"] == "confirm":

            # Confirmation must be explicitly recognized by rules.
            # An ML prediction alone cannot authorize a write operation.
            final_intent = "unknown"
            intent_source = "rule"

        else:

            final_intent = ml_result["intent"]
            intent_source = "ml"

        entity_details = entity_result["entity_details"]

        entity_issues = {
            name: details["status"]
            for name, details in entity_details.items()
            if details["status"]
            in {
                "invalid",
                "ambiguous",
                "past_date",
            }
        }

        return {
            "intent": final_intent,
            "entities": entity_result["entities"],
            "confidence": (ml_result["confidence"] if intent_source == "ml" else None),
            "intent_source": intent_source,
            "ml_intent": ml_result["intent"],
            "ml_confidence": ml_result["confidence"],
            "entity_details": entity_details,
            "entity_issues": entity_issues,
        }


@lru_cache(maxsize=1)
def get_pipeline():
    """Load the trained NLU pipeline once per process."""

    return NLUPipeline()


def parse_message(
    text: str,
    reference_date=None,
) -> dict:
    """Public NLU interface for dialogue integration."""

    return get_pipeline().parse(
        text,
        reference_date=reference_date,
    )


def main():

    reference_date = "2026-12-04"

    examples = [
        "Hello",
        "Track my shipment TRK1001",
        "Why is TRK1001 delayed?",
        "Reschedule TRK1001 to tomorrow afternoon",
        "Actually make it Monday morning",
        "My tracking ID is TRK1025",
        "TRK1001",
        "Yes, confirm",
        "Cancel my request",
        "Deliver next week",
        "Track TRK123",
        "Deliver yesterday",
        "Morning or evening",
        "Tell me a joke",
        "",
    ]

    print("\n========== UNIFIED NLU PIPELINE ==========")

    for text in examples:

        result = parse_message(
            text,
            reference_date=reference_date,
        )

        print(f"\nInput: {text!r}")

        print(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
