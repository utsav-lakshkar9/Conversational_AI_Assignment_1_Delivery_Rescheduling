"""Dialogue manager for the delivery rescheduling assistant (Person 2).

Responsibilities
----------------
* Call the NLU (``parse_message``) on every user message.
* Keep conversation state across turns (tracking ID, date, slot, goal).
* Slot filling: ask targeted questions for missing details.
* Clarification: ask again when the NLU marks an entity as invalid,
  ambiguous or a past date. Stored valid values are never overwritten
  by missing or invalid ones.
* Corrections: a new date or slot replaces the old one, invalidates any
  pending confirmation and is re-checked against the backend.
* Confirmation gate: the reschedule write runs only when a validated
  request is pending AND the user explicitly confirms (NLU rule intent).
* Failure handling: unknown shipment, non-reschedulable shipment, full
  slot, date outside the booking window, backend errors, out-of-scope.
* Honest outcomes: success is reported only from the backend's response.

Output
------
``handle(text)`` returns ``{"action": str, "payload": dict}``. The
response generator turns the action into user-facing text. The list of
actions is in ``ACTIONS`` below and documented in docs/dialogue_manager.md.

Backend interface (implemented by mocks.mock_backend.MockBackend; the
real backend must expose the same methods). Every method returns
``{"success": bool, "data": dict | None, "error_code": str | None,
"message": str | None}``:

* ``get_shipment(tracking_id)``
* ``get_bookable_dates()``                -> data["dates"]
* ``get_available_slots(date)``           -> data["slots"] {slot: remaining}
* ``check_slot(date, time_slot)``         -> data["available"], data["remaining"]
* ``reschedule(tracking_id, date, time_slot)`` -> data with confirmation_id
"""

from __future__ import annotations

import re

from dialogue.state import (
    AWAIT_CONFIRMATION,
    AWAIT_DATE,
    AWAIT_RESCHEDULE_OFFER,
    AWAIT_TIME_SLOT,
    AWAIT_TRACKING_ID,
    GOAL_DELAY,
    GOAL_RESCHEDULE,
    GOAL_TRACK,
    DialogueState,
)

SLOT_NAMES = ("tracking_id", "delivery_date", "time_slot")

ISSUE_STATUSES = {"invalid", "ambiguous", "past_date"}

# Messages that restart the conversation. Checked before the NLU because
# the NLU has no "restart" intent.
RESTART_PATTERN = re.compile(r"(?:start over|restart|reset|new request)[.!]?")

# Closing messages. The NLU has no goodbye intent, so these are handled
# like a cancel: a pending request is dropped without writing.
CLOSING_PATTERN = re.compile(
    r"(?:bye|goodbye|good bye|thanks|thank you|thanks a lot|that's all|that is all)"
    r"(?: bye)?[.!]*"
)

ACTIONS = {
    # prompts
    "ask_tracking_id",
    "ask_date",
    "ask_time_slot",
    "request_confirmation",
    "ask_correction",
    # information
    "shipment_status",
    "explain_delay",
    "already_scheduled",
    # clarification of NLU entity issues
    "invalid_tracking_id",
    "ambiguous_tracking_id",
    "invalid_date",
    "ambiguous_date",
    "past_date",
    "invalid_time_slot",
    "ambiguous_time_slot",
    # validation failures from the backend
    "shipment_not_found",
    "not_reschedulable",
    "date_unavailable",
    "no_slots_on_date",
    "slot_not_offered",
    "slot_unavailable",
    "service_error",
    # outcomes and conversation control
    "reschedule_success",
    "reschedule_cancelled",
    "nothing_to_confirm",
    "conversation_closed",
    "greeting",
    "out_of_scope",
    "not_understood",
    "empty_input",
    "restarted",
}

# Statuses for which a delivery can no longer be moved.
NON_RESCHEDULABLE_STATUSES = {"delivered", "returned", "cancelled"}


def default_nlu(text, reference_date=None):
    """Load the NLU lazily so tests can inject a different parser."""

    from nlu.nlu_pipeline import parse_message

    return parse_message(text, reference_date=reference_date)


class DialogueManager:
    """Rule-based, state-tracking dialogue manager for one conversation."""

    def __init__(self, backend, nlu=None, reference_date=None):
        self.backend = backend
        self.nlu = nlu if nlu is not None else default_nlu
        self.reference_date = reference_date
        self.state = DialogueState()
        self.last_nlu = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Start a fresh conversation."""

        self.state = DialogueState()
        self.last_nlu = None

    def handle(self, text: str) -> dict:
        """Process one user message and return the next action."""

        s = self.state
        s.turn_count += 1
        text = (text or "").strip()

        if not text:
            return self._result("empty_input", {"expected": s.awaiting})

        if RESTART_PATTERN.fullmatch(text.lower()):
            self.reset()
            return self._result("restarted", {})

        if CLOSING_PATTERN.fullmatch(text.lower()):
            return self._handle_cancel()

        try:
            nlu = self.nlu(text, reference_date=self.reference_date)
        except Exception as error:  # NLU failure must not crash the chat
            return self._result(
                "service_error",
                {"operation": "understanding", "message": str(error), "retry": True},
            )

        self.last_nlu = nlu
        intent = nlu.get("intent", "unknown")
        s.history.append({"user": text, "intent": intent})

        # Confirmation and cancellation act on the pending request only.
        if intent == "confirm":
            return self._handle_confirm()

        if intent == "cancel":
            return self._handle_cancel()

        # Out-of-scope messages must not change state (e.g. "weather today"
        # contains a date that is not a delivery request).
        if intent == "out_of_scope":
            return self._result("out_of_scope", {"resume": s.awaiting})

        changed, issues = self._merge_entities(nlu.get("entity_details") or {})

        if "time_slot" in changed:
            s.preferred_time_slot = None
        elif (
            "delivery_date" in changed
            and s.time_slot is None
            and s.preferred_time_slot
        ):
            # The user's slot was full on the old date: try it on the new date.
            s.time_slot = s.preferred_time_slot
            s.preferred_time_slot = None
            changed.add("time_slot")

        if intent == "greeting" and not changed and not issues:
            return self._result("greeting", {"resume": s.awaiting})

        # Any change to the requested date or slot invalidates an earlier
        # confirmation; the new values are re-validated below.
        if changed & {"delivery_date", "time_slot"}:
            s.pending_confirmation = False

        if issues:
            return self._clarify(issues[0])

        if intent == GOAL_RESCHEDULE or changed & {"delivery_date", "time_slot"}:
            s.goal = GOAL_RESCHEDULE
        elif intent in (GOAL_TRACK, GOAL_DELAY) and s.goal is None:
            s.goal = intent

        if intent == "correct_details" and not changed:
            return self._result(
                "ask_correction",
                {
                    "tracking_id": s.tracking_id,
                    "delivery_date": s.delivery_date,
                    "time_slot": s.time_slot,
                },
            )

        if intent == "unknown" and not changed:
            return self._result("not_understood", {"expected": s.awaiting})

        info_intent = intent if intent in (GOAL_TRACK, GOAL_DELAY) else None
        if changed & {"delivery_date", "time_slot"}:
            # The message also changes the request: continue rescheduling.
            info_intent = None
        return self._advance(info_intent=info_intent)

    # ------------------------------------------------------------------
    # State updates
    # ------------------------------------------------------------------

    def _merge_entities(self, details: dict):
        """Copy valid entities into state; collect entity issues.

        Returns (set of changed slot names, list of issues). Missing values
        never overwrite stored ones. A new tracking ID resets everything
        that depended on the old shipment.
        """

        s = self.state
        changed = set()
        issues = []

        for name in SLOT_NAMES:
            entity = details.get(name) or {"status": "missing"}
            status = entity.get("status", "missing")

            if status == "valid":
                value = entity.get("value")
                if getattr(s, name) == value:
                    continue
                if name == "tracking_id":
                    # New shipment: drop the old shipment and its request.
                    # The goal (e.g. reschedule) is kept.
                    s.clear_shipment()
                setattr(s, name, value)
                changed.add(name)

            elif status in ISSUE_STATUSES:
                issues.append(
                    {
                        "entity": name,
                        "status": status,
                        "raw_value": entity.get("raw_value"),
                        "value": entity.get("value"),
                    }
                )

        return changed, issues

    # ------------------------------------------------------------------
    # Main decision logic
    # ------------------------------------------------------------------

    def _advance(self, info_intent=None) -> dict:
        """Decide the next step from the current state."""

        s = self.state

        # 1. A tracking ID is needed for every task.
        if s.tracking_id is None:
            s.awaiting = AWAIT_TRACKING_ID
            return self._result("ask_tracking_id", {"goal": s.goal})

        # 2. Look the shipment up once per tracking ID.
        just_looked_up = False
        if s.shipment is None:
            response = self._call("get_shipment", s.tracking_id)
            if not response["success"]:
                if response["error_code"] == "not_found":
                    unknown_id = s.tracking_id
                    s.clear_shipment()
                    s.awaiting = AWAIT_TRACKING_ID
                    return self._result(
                        "shipment_not_found", {"tracking_id": unknown_id}
                    )
                # Keep the ID; the lookup is retried on the next turn.
                return self._service_error(response, "shipment lookup")
            s.shipment = response["data"]
            just_looked_up = True

        shipment = s.shipment
        reschedulable = self._is_reschedulable(shipment)

        # 3. Information requests (track / delay), with an offer to
        #    reschedule when the user has not asked for it yet.
        if info_intent or s.goal in (GOAL_TRACK, GOAL_DELAY, None):
            if s.goal != GOAL_RESCHEDULE:
                action = (
                    "explain_delay"
                    if GOAL_DELAY in (info_intent, s.goal)
                    or shipment.get("delay_reason")
                    else "shipment_status"
                )
                offer = reschedulable
                s.awaiting = AWAIT_RESCHEDULE_OFFER if offer else None
                return self._result(
                    action, {"shipment": shipment, "offer_reschedule": offer}
                )

            # Mid-reschedule question: answer it, then remind what is next.
            action = "explain_delay" if info_intent == GOAL_DELAY else "shipment_status"
            return self._result(
                action,
                {
                    "shipment": shipment,
                    "offer_reschedule": False,
                    "resume": s.awaiting,
                },
            )

        # 4. Reschedule flow.
        extra = {"shipment": shipment} if just_looked_up else {}

        if not reschedulable:
            s.clear_request()
            s.goal = None
            s.awaiting = None
            return self._result("not_reschedulable", {"shipment": shipment})

        if s.delivery_date is None:
            return self._ask_date(extra)

        if s.time_slot is None:
            return self._ask_time_slot(extra)

        if (
            s.delivery_date == shipment.get("delivery_date")
            and s.time_slot == shipment.get("time_slot")
        ):
            s.clear_request()
            s.awaiting = AWAIT_DATE
            return self._result(
                "already_scheduled", {**extra, "shipment": shipment}
            )

        response = self._call("check_slot", s.delivery_date, s.time_slot)
        if not response["success"]:
            return self._handle_slot_error(response, extra)

        if not response["data"].get("available"):
            return self._slot_unavailable(extra, reason="full")

        s.pending_confirmation = True
        s.awaiting = AWAIT_CONFIRMATION
        return self._result(
            "request_confirmation",
            {
                **extra,
                "tracking_id": s.tracking_id,
                "delivery_date": s.delivery_date,
                "time_slot": s.time_slot,
                "current_date": shipment.get("delivery_date"),
                "current_time_slot": shipment.get("time_slot"),
            },
        )

    def _ask_date(self, extra=None, action="ask_date", payload=None) -> dict:
        s = self.state
        s.awaiting = AWAIT_DATE
        response = self._call("get_bookable_dates")
        if not response["success"]:
            return self._service_error(response, "date lookup")
        return self._result(
            action,
            {
                **(extra or {}),
                **(payload or {}),
                "available_dates": response["data"]["dates"],
            },
        )

    def _ask_time_slot(self, extra=None) -> dict:
        s = self.state
        response = self._call("get_available_slots", s.delivery_date)
        if not response["success"]:
            return self._handle_slot_error(response, extra)

        slots = response["data"]["slots"]
        if not slots:
            bad_date = s.delivery_date
            s.delivery_date = None
            return self._ask_date(
                extra, action="no_slots_on_date", payload={"date": bad_date}
            )

        s.awaiting = AWAIT_TIME_SLOT
        return self._result(
            "ask_time_slot",
            {
                **(extra or {}),
                "delivery_date": s.delivery_date,
                "available_slots": slots,
            },
        )

    def _handle_slot_error(self, response, extra=None) -> dict:
        """Map backend validation errors for a date/slot to actions."""

        s = self.state
        code = response.get("error_code")

        if code == "date_out_of_range":
            bad_date = s.delivery_date
            s.delivery_date = None
            s.pending_confirmation = False
            return self._ask_date(
                extra,
                action="date_unavailable",
                payload={"date": bad_date, "message": response.get("message")},
            )

        if code == "unsupported_slot":
            bad_slot = s.time_slot
            s.time_slot = None
            s.pending_confirmation = False
            slots = self._call("get_available_slots", s.delivery_date)
            s.awaiting = AWAIT_TIME_SLOT
            return self._result(
                "slot_not_offered",
                {
                    **(extra or {}),
                    "time_slot": bad_slot,
                    "delivery_date": s.delivery_date,
                    "available_slots": (slots["data"] or {}).get("slots", {})
                    if slots["success"]
                    else {},
                },
            )

        return self._service_error(response, "slot availability check")

    def _slot_unavailable(self, extra=None, reason="full") -> dict:
        """The chosen slot has no capacity: offer alternatives on that date."""

        s = self.state
        bad_slot = s.time_slot
        s.time_slot = None
        s.preferred_time_slot = bad_slot
        s.pending_confirmation = False

        response = self._call("get_available_slots", s.delivery_date)
        if not response["success"]:
            return self._service_error(response, "slot availability check")

        alternatives = response["data"]["slots"]
        if not alternatives:
            bad_date = s.delivery_date
            s.delivery_date = None
            return self._ask_date(
                extra,
                action="no_slots_on_date",
                payload={"date": bad_date, "time_slot": bad_slot},
            )

        s.awaiting = AWAIT_TIME_SLOT
        return self._result(
            "slot_unavailable",
            {
                **(extra or {}),
                "delivery_date": s.delivery_date,
                "time_slot": bad_slot,
                "reason": reason,
                "available_slots": alternatives,
            },
        )

    # ------------------------------------------------------------------
    # Confirmation, write and cancellation
    # ------------------------------------------------------------------

    def _handle_confirm(self) -> dict:
        s = self.state

        if s.pending_confirmation:
            return self._execute_reschedule()

        if s.awaiting == AWAIT_RESCHEDULE_OFFER:
            s.goal = GOAL_RESCHEDULE
            return self._advance()

        return self._result("nothing_to_confirm", {"expected": s.awaiting})

    def _execute_reschedule(self) -> dict:
        """Run the write. Report only what the backend actually returned."""

        s = self.state
        response = self._call(
            "reschedule", s.tracking_id, s.delivery_date, s.time_slot
        )

        if response["success"]:
            outcome = response["data"]
            s.last_outcome = outcome
            s.shipment = None  # force a fresh lookup if the user continues
            s.clear_request()
            s.goal = None
            s.awaiting = None
            return self._result("reschedule_success", {"summary": outcome})

        code = response.get("error_code")
        s.pending_confirmation = False

        if code == "slot_full":
            # Someone else took the last place between check and confirm.
            return self._slot_unavailable(reason="taken_before_confirmation")

        if code in ("date_out_of_range", "unsupported_slot"):
            return self._handle_slot_error(response)

        if code == "not_reschedulable":
            s.clear_request()
            s.goal = None
            s.awaiting = None
            return self._result("not_reschedulable", {"shipment": s.shipment})

        # Unknown failure: nothing changed; allow an explicit retry.
        s.pending_confirmation = True
        s.awaiting = AWAIT_CONFIRMATION
        return self._service_error(response, "reschedule")

    def _handle_cancel(self) -> dict:
        s = self.state

        if s.pending_confirmation or s.delivery_date or s.time_slot or (
            s.goal == GOAL_RESCHEDULE
        ):
            s.clear_request()
            s.goal = None
            s.awaiting = None
            current = s.shipment or {}
            return self._result(
                "reschedule_cancelled",
                {
                    "tracking_id": s.tracking_id,
                    "current_date": current.get("delivery_date"),
                    "current_time_slot": current.get("time_slot"),
                },
            )

        s.awaiting = None
        return self._result("conversation_closed", {"last_outcome": s.last_outcome})

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _clarify(self, issue: dict) -> dict:
        """Ask the user to fix an invalid, ambiguous or past entity."""

        s = self.state
        entity, status = issue["entity"], issue["status"]
        s.awaiting = entity

        if entity == "tracking_id":
            action = (
                "ambiguous_tracking_id"
                if status == "ambiguous"
                else "invalid_tracking_id"
            )
            return self._result(
                action,
                {
                    "raw_value": issue["raw_value"],
                    "expected_format": "TRK followed by 4 digits",
                },
            )

        if entity == "delivery_date":
            action = {
                "past_date": "past_date",
                "ambiguous": "ambiguous_date",
            }.get(status, "invalid_date")
            return self._result(action, {"raw_value": issue["raw_value"]})

        action = "ambiguous_time_slot" if status == "ambiguous" else "invalid_time_slot"
        return self._result(action, {"raw_value": issue["raw_value"]})

    def _is_reschedulable(self, shipment: dict) -> bool:
        if "reschedulable" in shipment:
            return bool(shipment["reschedulable"])
        return shipment.get("status") not in NON_RESCHEDULABLE_STATUSES

    def _call(self, method: str, *args) -> dict:
        """Call the backend; convert exceptions into a failed response."""

        try:
            response = getattr(self.backend, method)(*args)
        except Exception as error:
            return {
                "success": False,
                "data": None,
                "error_code": "service_unavailable",
                "message": str(error),
            }

        if not isinstance(response, dict) or "success" not in response:
            return {
                "success": False,
                "data": None,
                "error_code": "invalid_response",
                "message": f"Unexpected backend response from {method}",
            }
        return response

    def _service_error(self, response: dict, operation: str) -> dict:
        return self._result(
            "service_error",
            {
                "operation": operation,
                "error_code": response.get("error_code"),
                "message": response.get("message"),
                "retry": True,
                "changes_made": False,
            },
        )

    def _result(self, action: str, payload: dict) -> dict:
        assert action in ACTIONS, action
        self.state.history.append({"assistant": action})
        return {"action": action, "payload": payload}
