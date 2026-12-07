"""Conversation state for the delivery rescheduling dialogue manager.

The state lives in memory for one conversation (one session). It records
what the user has told us so far, what the backend has confirmed, and what
the assistant is currently waiting for.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

# Goals the user can be pursuing in a conversation.
GOAL_TRACK = "track_shipment"
GOAL_DELAY = "check_delay"
GOAL_RESCHEDULE = "reschedule_delivery"

# What the assistant is waiting for next (used for re-prompting).
AWAIT_TRACKING_ID = "tracking_id"
AWAIT_DATE = "delivery_date"
AWAIT_TIME_SLOT = "time_slot"
AWAIT_CONFIRMATION = "confirmation"
AWAIT_RESCHEDULE_OFFER = "reschedule_offer"


@dataclass
class DialogueState:
    """Everything the assistant remembers during one conversation."""

    # User goal for this conversation (track, delay or reschedule).
    goal: str | None = None

    # Slots. Only validated values are ever stored here.
    tracking_id: str | None = None
    delivery_date: str | None = None
    time_slot: str | None = None

    # Slot the user asked for that was full; re-tried if they change date.
    preferred_time_slot: str | None = None

    # Shipment record returned by the backend lookup for tracking_id.
    shipment: dict | None = None

    # Confirmation gate: True only while the current validated
    # date/slot are waiting for an explicit "confirm".
    pending_confirmation: bool = False

    # What the last assistant turn asked for.
    awaiting: str | None = None

    # Result of the last completed reschedule (for the closing summary).
    last_outcome: dict | None = None

    turn_count: int = 0
    history: list = field(default_factory=list)

    def clear_request(self) -> None:
        """Forget the requested date/slot and any pending confirmation."""

        self.delivery_date = None
        self.time_slot = None
        self.preferred_time_slot = None
        self.pending_confirmation = False

    def clear_shipment(self) -> None:
        """Forget the shipment and everything that depended on it."""

        self.tracking_id = None
        self.shipment = None
        self.clear_request()

    def snapshot(self) -> dict:
        """Serializable copy of the state, without the turn history."""

        data = asdict(self)
        data.pop("history", None)
        return data
