import unittest
from delivery_assistant.assistant import DeliveryAssistant

class DeliveryAssistantTests(unittest.TestCase):
    def setUp(self):
        self.bot = DeliveryAssistant()

    def test_lookup_existing_shipment(self):
        self.assertIn("TRK1001", self.bot.handle("Track TRK1001"))

    def test_unknown_tracking_id(self):
        self.assertIn("couldn't find", self.bot.handle("TRK9999"))

    def test_asks_for_tracking_id(self):
        self.assertIn("tracking ID", self.bot.handle("I need to reschedule"))

    def test_explains_delay(self):
        self.bot.handle("TRK1001")
        self.assertIn("Weather disruption", self.bot.handle("Why is it delayed?"))

    def test_asks_for_slot(self):
        self.bot.handle("TRK1001")
        self.bot.handle("2026-12-08")
        self.assertIn("Available slots", self.bot.handle("2026-12-08"))

    def test_full_slot_rejected(self):
        self.bot.handle("TRK1001")
        response = self.bot.handle("2026-12-09 evening")
        self.assertIn("unavailable", response)

    def test_confirmation_required(self):
        self.bot.handle("TRK1001")
        response = self.bot.handle("2026-12-08 evening")
        self.assertIn("Please confirm", response)

    def test_confirm_writes_mock_reservation(self):
        self.bot.handle("TRK1001")
        self.bot.handle("2026-12-08 evening")
        response = self.bot.handle("confirm")
        self.assertIn("Rescheduling successful", response)
        self.assertIn("Confirmation ID", response)

    def test_cancel_does_not_write(self):
        self.bot.handle("TRK1001")
        self.bot.handle("2026-12-08 evening")
        response = self.bot.handle("cancel")
        self.assertIn("No changes", response)

    def test_date_correction_rechecks_slot(self):
        self.bot.handle("TRK1001")
        self.bot.handle("2026-12-08 evening")
        response = self.bot.handle("make it 2026-12-09 instead")
        self.assertIn("unavailable", response)

if __name__ == "__main__":
    unittest.main()
