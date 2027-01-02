import unittest

from src.core import Event, Kind, Message, State, Status, Store, new_id

SESSION = new_id("ses")


def event(value=20.0, at=1.0, source="a", **kw):
    kw.setdefault("unit", "degC")
    return Event(SESSION, "motor", "temp", at, source, value, **kw)


def message(*events):
    return Message(SESSION, "gateway", events)


class CoreProfile(unittest.TestCase):
    def setUp(self):
        self.store = Store(assess=lambda s: 0.1 if s == "weak" else 0.9)
        self.store.register("motor", "temp", "degC", threshold=70, tolerance=10, window=5)

    def send(self, e, now=100.0):
        return self.store.receive(message(e), now)[0]

    def status(self):
        return self.store.status("motor", "temp")

    def test_C00_ID_003_ids_are_unique(self):
        self.assertEqual(len({new_id("ses") for _ in range(1000)}), 1000)
        self.assertNotEqual(event().event_id, event().event_id)

    def test_C00_ID_005_one_event_in_two_messages_has_one_effect(self):
        e = event()
        self.assertEqual(self.send(e), "accepted")
        self.assertEqual(self.send(e), "duplicate_event")

    def test_C00_ID_006_retried_message_has_one_effect(self):
        m = message(event())
        self.assertEqual(self.store.receive(m, 1), ["accepted"])
        self.assertEqual(self.store.receive(m, 2), ["duplicate_message"])
        other = Message(SESSION, "gateway", (event(99),), m.message_id)
        self.assertEqual(self.store.receive(other, 3), ["message_id_reused"])
        self.assertEqual(self.store.value("motor", "temp"), 20.0)

    def test_C00_TIM_003_late_event_does_not_overwrite(self):
        self.send(event(30, at=10), now=100)
        self.assertEqual(self.send(event(50, at=5), now=101), "stale")
        self.assertEqual(self.store.value("motor", "temp"), 30)
        last = self.store.log[-1]
        self.assertEqual((last.event.occurred_at, last.recorded_at), (5, 101))

    def test_C00_UNT_001_unit_and_registration_required(self):
        with self.assertRaises(ValueError):
            self.store.register("motor", "load", "", threshold=1)
        self.assertEqual(self.send(event(unit="")), "rejected_unit")

    def test_C00_UNT_002_wrong_unit_is_rejected(self):
        self.assertEqual(self.send(event(200, unit="degF")), "rejected_unit")
        self.assertIsNone(self.store.value("motor", "temp"))

    def test_C00_TYP_005_missing_and_invalid_are_distinct(self):
        self.assertEqual(self.send(event(None, state=State.MISSING)), "missing")
        self.assertEqual(self.send(event(float("nan"), at=2)), "invalid")

    def test_C00_EPI_008_missing_is_not_normal(self):
        self.assertIs(self.status(), Status.UNKNOWN)
        self.send(event(20))
        self.assertIs(self.status(), Status.NORMAL)
        self.send(event(None, at=2, state=State.MISSING))
        self.assertIs(self.status(), Status.UNKNOWN)

    def test_C00_EPI_008_missing_does_not_clear_alarm(self):
        self.send(event(90))
        self.send(event(None, at=2, state=State.MISSING))
        self.assertIs(self.status(), Status.ALARM)

    def test_C00_EPI_001_inference_is_not_an_observation(self):
        self.assertEqual(self.send(event(90, kind=Kind.INFERENCE)), "logged_not_observed")
        self.assertIs(self.status(), Status.UNKNOWN)

    def test_C00_EPI_004_confidence_origins_are_stored_separately(self):
        self.send(event(source="weak", declared_confidence=1.0))
        record = self.store.log[-1]
        self.assertEqual((record.event.declared_confidence, record.assessed_confidence), (1.0, 0.1))

    def test_C00_EPI_005_declared_confidence_cannot_clear_alarm(self):
        self.send(event(90))
        self.send(event(20, at=20, source="weak", declared_confidence=1.0))
        self.assertIs(self.status(), Status.ALARM)
        self.send(event(20, at=40))
        self.assertIs(self.status(), Status.NORMAL)

    def test_C00_EPI_006_conflict_keeps_both_until_resolved(self):
        first, second = event(20, at=1, source="a"), event(60, at=2, source="b")
        self.send(first)
        self.assertEqual(self.send(second), "quarantined")
        self.assertIs(self.status(), Status.CONFLICT)
        self.assertIsNone(self.store.value("motor", "temp"))
        self.assertEqual(self.store.conflict("motor", "temp"), (first.event_id, second.event_id))
        self.store.resolve("motor", "temp", first.event_id, "operator", "checked", 3)
        self.assertEqual(self.store.value("motor", "temp"), 20)

    def test_C00_EPI_006_dangerous_conflict_raises_alarm(self):
        self.send(event(20, at=1, source="a"))
        self.send(event(95, at=2, source="b"))
        self.assertIs(self.status(), Status.ALARM)

    def test_C00_EPI_007_everything_received_is_logged(self):
        m = message(event(), event(unit="K"), event(None, state=State.MISSING))
        self.store.receive(m, 1)
        self.store.receive(m, 2)
        self.assertEqual(len(self.store.log), 6)


if __name__ == "__main__":
    unittest.main()
