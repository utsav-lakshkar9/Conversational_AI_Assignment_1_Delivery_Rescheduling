"""Group 160 Delivery Rescheduling Assistant: application entry point.

Pipeline for every user message:

    text -> NLU (nlu.parse_message)                 intent + entities
         -> DialogueManager.handle                   state, next action
              -> DeliveryService (mock backend)      lookup / check / write
         -> generate_response(action, payload)       reply text

Run from the repository root:

    python app.py                          # reference date 2026-12-08
    python app.py --reference-date today   # use today's date for the NLU

The synthetic data in data/mock_backend is generated for 2026-12-08, so
keep the default reference date for demonstrations and tests.
"""

from __future__ import annotations

import argparse
from datetime import date

from backend.delivery_service import DeliveryService
from dialogue.dialogue_manager import DialogueManager
from response import generate_response

DEFAULT_REFERENCE_DATE = "2026-12-08"


def build_assistant(reference_date=DEFAULT_REFERENCE_DATE):
    """Create one assistant (one conversation) with fresh backend data."""

    return DialogueManager(DeliveryService(), reference_date=reference_date)


def chat(manager, text):
    """Process one user message and return the reply text."""

    result = manager.handle(text)
    return generate_response(result["action"], result["payload"])


def main():
    parser = argparse.ArgumentParser(description="Delivery rescheduling assistant")
    parser.add_argument("--reference-date", default=DEFAULT_REFERENCE_DATE)
    parser.add_argument(
        "--debug", action="store_true", help="show the dialogue action for each turn"
    )
    args = parser.parse_args()

    reference = (
        date.today().isoformat()
        if args.reference_date == "today"
        else args.reference_date
    )

    manager = build_assistant(reference)
    print("Delivery Rescheduling Assistant (Group 160, synthetic data)")
    print(f"Reference date: {reference}. Type 'quit' to exit, 'start over' to reset.")
    print("Try: 'Why is TRK1001 delayed?' or 'Reschedule TRK1002 to Saturday morning'")

    while True:
        try:
            text = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.strip().lower() in {"quit", "exit"}:
            break

        result = manager.handle(text)
        print("Assistant:", generate_response(result["action"], result["payload"]))
        if args.debug:
            print(f"  [action: {result['action']}]")


if __name__ == "__main__":
    main()
