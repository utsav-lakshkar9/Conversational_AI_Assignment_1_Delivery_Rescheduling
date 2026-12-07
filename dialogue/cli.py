"""Run the dialogue manager interactively from the terminal.

Usage (from the repository root):

    python -m dialogue.cli                         # reference date 2026-12-08
    python -m dialogue.cli --reference-date today
    python -m dialogue.cli --show-state            # print state after each turn

Each turn prints the dialogue action and payload. If the response
generator (response.generate_response, Person 4) is available it is used
for the reply text; otherwise a short placeholder summary is printed.
"""

from __future__ import annotations

import argparse
import json
from datetime import date

from dialogue.dialogue_manager import DialogueManager
from mocks.mock_backend import MockBackend


def _load_response_generator():
    try:
        from response import generate_response  # type: ignore

        return generate_response
    except ImportError:
        return None


def describe(action, payload):
    """Minimal fallback text so the CLI is readable without Person 4's module."""

    if action == "request_confirmation":
        return (
            f"Move {payload['tracking_id']} to {payload['delivery_date']} "
            f"{payload['time_slot']}? Reply 'confirm' or 'cancel'."
        )
    if action == "reschedule_success":
        s = payload["summary"]
        return (
            f"Done. Confirmation {s['confirmation_id']}: {s['tracking_id']} now "
            f"{s['delivery_date']} {s['time_slot']} (was {s['previous_date']} "
            f"{s['previous_time_slot']})."
        )
    return action.replace("_", " ")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference-date", default="2026-12-08")
    parser.add_argument("--show-state", action="store_true")
    args = parser.parse_args()

    reference = (
        date.today().isoformat()
        if args.reference_date == "today"
        else args.reference_date
    )

    manager = DialogueManager(MockBackend(reference), reference_date=reference)
    generate = _load_response_generator()

    print(
        "Delivery rescheduling assistant - dialogue demo "
        f"(reference date {reference})"
    )
    print(
        "Try: 'Reschedule TRK1001', 'why is TRK1001 late', "
        "'make it Saturday'. 'quit' to exit."
    )

    while True:
        try:
            text = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.strip().lower() in {"quit", "exit"}:
            break

        result = manager.handle(text)
        action, payload = result["action"], result["payload"]
        reply = generate(action, payload) if generate else describe(action, payload)

        print(f"Assistant: {reply}")
        print(f"  [action] {action}")
        print(f"  [payload] {json.dumps(payload, default=str)}")
        if args.show_state:
            print(f"  [state] {json.dumps(manager.state.snapshot(), default=str)}")


if __name__ == "__main__":
    main()
