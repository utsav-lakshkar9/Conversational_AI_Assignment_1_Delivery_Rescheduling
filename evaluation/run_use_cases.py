"""Run the five demonstration use cases through the full application.

Prints each conversation and saves a Markdown transcript to
docs/transcripts/use_case_transcripts.md for the assignment report.

Usage (from the repository root):

    python -m evaluation.run_use_cases
"""

from __future__ import annotations

import datetime
import socket
import subprocess
from pathlib import Path

import app

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "transcripts"
REFERENCE_DATE = "2026-12-08"

USE_CASES = [
    (
        "UC1",
        "Track a shipment and explain the delay",
        ["Why is my parcel TRK1001 delayed?"],
    ),
    (
        "UC2",
        "Multi-turn reschedule with slot filling",
        [
            "I want to reschedule my delivery",
            "TRK1002",
            "Saturday",
            "morning",
            "confirm",
        ],
    ),
    (
        "UC3",
        "Several details in one message",
        ["Reschedule TRK1002 to Saturday morning", "confirm"],
    ),
    (
        "UC4",
        "User correction after the confirmation prompt",
        ["Reschedule TRK1002 to Saturday morning", "make it Monday instead", "confirm"],
    ),
    (
        "UC5",
        "Full slot, alternatives, date change keeps the preferred slot",
        [
            "Reschedule TRK1001 to Friday afternoon",
            "Actually make it Saturday",
            "confirm",
        ],
    ),
]


def current_commit():
    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    )
    return result.stdout.strip() or "unknown"


def run_use_case(messages):
    """Return [(user text, action, reply)] for one fresh conversation."""

    manager = app.build_assistant(REFERENCE_DATE)
    turns = []
    for text in messages:
        result = manager.handle(text)
        reply = app.generate_response(result["action"], result["payload"])
        turns.append((text, result["action"], reply))
    return turns


def main():
    generated = datetime.datetime.now().isoformat(timespec="seconds")
    lines = [
        "# Use-case transcripts",
        "",
        f"Generated {generated} on host `{socket.gethostname()}`, commit "
        f"`{current_commit()}`, reference date {REFERENCE_DATE}.",
        "",
    ]

    for uc_id, title, messages in USE_CASES:
        print(f"=== {uc_id}: {title}")
        lines += [
            f"## {uc_id}: {title}",
            "",
            "| Turn | User | Action | Assistant |",
            "|---|---|---|---|",
        ]
        for turn, (text, action, reply) in enumerate(run_use_case(messages), 1):
            print(f"You: {text}\nAssistant [{action}]: {reply}\n")
            safe_reply = reply.replace("|", "/")
            lines.append(f"| {turn} | {text} | `{action}` | {safe_reply} |")
        lines.append("")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / "use_case_transcripts.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
