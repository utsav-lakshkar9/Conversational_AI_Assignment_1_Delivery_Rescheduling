"""Stateful task-oriented conversational assistant."""
import re
from datetime import date
from .data import get_shipment, available_slots, reserve_slot

class DeliveryAssistant:
    def __init__(self):
        self.state = {
            "tracking_id": None, "shipment": None,
            "requested_date": None, "requested_slot": None,
            "pending_confirmation": False, "last_slots": {}
        }

    def reset(self):
        self.__init__()

    def _extract_tracking(self, text):
        match = re.search(r"\bTRK\d{4}\b", text.upper())
        return match.group(0) if match else None

    def _extract_date(self, text):
        match = re.search(r"\b(2026-12-(?:0[8-9]|10))\b", text)
        return match.group(1) if match else None

    def _extract_slot(self, text):
        patterns = {
            "morning": "09:00-12:00", "afternoon": "12:00-15:00",
            "evening": "15:00-18:00"
        }
        low = text.lower()
        for word, slot in patterns.items():
            if word in low:
                return slot
        match = re.search(r"\b(?:09:00-12:00|12:00-15:00|15:00-18:00)\b", text)
        return match.group(0) if match else None

    def _shipment_summary(self):
        s = self.state["shipment"]
        delay = f" Delay reason: {s['delay_reason']}." if s["delay_reason"] else ""
        return (f"Shipment {s['tracking_id']} is {s['status']} with {s['carrier']}. "
                f"Destination: {s['destination']}. Expected date: {s['expected_date']}, "
                f"window: {s['current_window']}. Latest update: {s['latest_update']}.{delay}")

    def handle(self, text):
        text = text.strip()
        if not text:
            return "Please enter a message."

        low = text.lower()
        tracking = self._extract_tracking(text)
        if tracking:
            shipment = get_shipment(tracking)
            self.state.update({"tracking_id": tracking, "shipment": shipment,
                               "requested_date": None, "requested_slot": None,
                               "pending_confirmation": False})
            if not shipment:
                return f"I couldn't find a shipment for {tracking}. Please check the tracking ID."
            return self._shipment_summary() + " Would you like to reschedule delivery?"

        if any(w in low for w in ["yes", "confirm", "go ahead", "book it"]) and self.state["pending_confirmation"]:
            ok, message = reserve_slot(self.state["requested_date"], self.state["requested_slot"])
            self.state["pending_confirmation"] = False
            if not ok:
                return f"I couldn't complete the reschedule: {message} Please choose another slot."
            return (f"Rescheduling successful (mock service). Confirmation ID: "
                    f"RS-{self.state['tracking_id']}-{self.state['requested_date'].replace('-', '')}. "
                    f"New delivery: {self.state['requested_date']} "
                    f"{self.state['requested_slot']}. {message}")

        if any(w in low for w in ["no", "cancel", "don't", "do not"]) and self.state["pending_confirmation"]:
            self.state["pending_confirmation"] = False
            self.state["requested_date"] = None
            self.state["requested_slot"] = None
            return "No changes were made. Your existing delivery schedule remains unchanged."

        if not self.state["shipment"]:
            return "Please provide your tracking ID (for example, TRK1001) so I can look up the shipment."

        if any(w in low for w in ["why", "delay", "reason", "status"]):
            return self._shipment_summary()

        # A changed date or time invalidates the previous pending confirmation.
        new_date = self._extract_date(text)
        new_slot = self._extract_slot(text)
        if new_date:
            self.state["requested_date"] = new_date
            self.state["pending_confirmation"] = False
        if new_slot:
            self.state["requested_slot"] = new_slot
            self.state["pending_confirmation"] = False

        if not self.state["requested_date"]:
            return "Which delivery date would you prefer? Available dates in this demo are 2026-12-08, 2026-12-09 and 2026-12-10."
        slots = available_slots(self.state["requested_date"])
        self.state["last_slots"] = slots
        if not slots:
            return "There are no available slots on that date. Please choose another listed date."
        if not self.state["requested_slot"]:
            choices = ", ".join(f"{slot} ({capacity} capacity)" for slot, capacity in slots.items())
            return f"Available slots for {self.state['requested_date']}: {choices}. Which would you like?"
        if self.state["requested_slot"] not in slots:
            return (f"{self.state['requested_slot']} is unavailable for {self.state['requested_date']}. "
                    f"Available slots: {', '.join(slots.keys())}. Please choose another.")
        self.state["pending_confirmation"] = True
        return (f"Please confirm rescheduling {self.state['tracking_id']} to "
                f"{self.state['requested_date']} {self.state['requested_slot']}. "
                "Reply 'confirm' to proceed or 'cancel' to keep the existing schedule.")

def main():
    bot = DeliveryAssistant()
    print("Group 160 Delivery Rescheduling Assistant (synthetic demo)")
    print("Try: TRK1001 | 2026-12-08 | evening | confirm | type 'quit' to exit")
    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if message.lower().strip() in {"quit", "exit"}:
            print("Goodbye.")
            break
        print("Assistant:", bot.handle(message))

if __name__ == "__main__":
    main()
