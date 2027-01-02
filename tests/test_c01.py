import unittest

from src.context_management import ContextSnapshot, ContextStore
from src.core import Event, Message, Status, Store, new_id

SESSION = new_id("ses")


def event(value, at, source, unit="degC"):
    return Event(SESSION, "motor", "temp", at, source, value, unit=unit)


class Memory(unittest.TestCase):
    def setUp(self):
        self.store = Store(assess=lambda s: 0.1 if s.startswith("weak") else 0.9)
        self.store.register("motor", "temp", "degC", threshold=70, tolerance=10, window=5)

    def send(self, value, at, source):
        e = event(value, at, source)
        return e, self.store.receive(Message(SESSION, "gw", (e,)), at)[0]

    def status(self):
        return self.store.status("motor", "temp")

    def test_C01_MEM_001_journal_cannot_be_edited(self):
        self.send(20, 1, "a")
        self.assertIsInstance(self.store.log, tuple)

    def test_C01_MEM_003_MEM_004_replay_gives_identical_state(self):
        m = Message(SESSION, "gw", (event(20, 1, "a"),))
        self.store.receive(m, 1)
        self.store.receive(m, 2)
        bad, _ = self.send(40, 3, "b")
        self.store.resolve("motor", "temp", bad.event_id, "operator", "checked", 4)
        self.send(90, 20, "a")
        self.store.assess = lambda s: 0.0           # replay must reuse stored confidence
        copy = self.store.rebuild()
        self.assertEqual(copy.snapshot(), self.store.snapshot())
        self.assertEqual(copy.log, self.store.log)
        self.assertEqual(copy.receive(m, 30), ["duplicate_message"])

    def test_C01_CNF_001_untrusted_danger_raises_conflict_and_alarm(self):
        self.send(20, 1, "a")
        self.assertEqual(self.send(95, 2, "weak")[1], "quarantined")
        self.assertIs(self.status(), Status.ALARM)

    def test_C01_CNF_001_danger_during_conflict_raises_alarm(self):
        self.send(20, 1, "a")
        self.send(40, 2, "b")
        self.assertIs(self.status(), Status.CONFLICT)
        self.send(95, 3, "c")
        self.assertIs(self.status(), Status.ALARM)

    def test_C01_CNF_002_two_trusted_sources_conflict(self):
        self.send(20, 1, "a")
        self.assertEqual(self.send(40, 2, "b")[1], "quarantined")

    def test_C01_CNF_003_untrusted_safe_reading_does_not_block(self):
        self.send(20, 1, "a")
        self.assertEqual(self.send(40, 2, "weak")[1], "noted_untrusted")
        self.assertEqual(self.store.value("motor", "temp"), 20)
        self.assertIs(self.status(), Status.NORMAL)

    def test_C01_CNF_004_trusted_replaces_untrusted(self):
        self.send(40, 1, "weak")
        self.assertEqual(self.send(20, 2, "a")[1], "accepted")
        self.assertEqual(self.store.value("motor", "temp"), 20)

    def test_C01_CNF_006_CNF_007_resolution_recorded_alarm_remains(self):
        first, _ = self.send(20, 1, "a")
        self.send(95, 2, "b")
        with self.assertRaises(ValueError):
            self.store.resolve("motor", "temp", first.event_id, "", "x", 3)
        self.store.resolve("motor", "temp", first.event_id, "operator", "sensor b faulty", 3)
        entry = self.store.log[-1]
        self.assertEqual((entry.by, entry.reason, entry.at), ("operator", "sensor b faulty", 3))
        self.assertIs(self.status(), Status.ALARM)


class Context(unittest.TestCase):
    def setUp(self):
        self.store = ContextStore()
        self.v1 = self.store.save(ContextSnapshot("n", 0, short_term={"x": 1}))

    def test_C01_CTX_001_CTX_002_old_version_stays_readable(self):
        self.v1.short_term["x"] = 2
        self.assertEqual(self.store.save(self.v1).version, 2)
        self.assertEqual(self.store.restore("n", 1).short_term["x"], 1)

    def test_C01_CTX_003_stale_update_is_rejected(self):
        self.store.save(self.v1)
        with self.assertRaises(ValueError):
            self.store.save(self.v1)

    def test_C01_CTX_004_closed_id_is_not_reused(self):
        self.store.discard("n")
        self.assertIsNone(self.store.restore("n"))
        with self.assertRaises(ValueError):
            self.store.save(ContextSnapshot("n", 0))
        self.assertEqual(self.store.restore("n", 1).version, 1)

    def test_C01_CTX_005_pending_events_ordered_and_once(self):
        a, b = {"event_id": "a"}, {"event_id": "b"}
        self.store.enqueue_pending("n", [a, b])
        self.store.enqueue_pending("n", [a])
        self.assertEqual(self.store.resume("n")[1], [a, b])
        self.store.enqueue_pending("n", [b])
        self.assertEqual(self.store.resume("n")[1], [])


if __name__ == "__main__":
    unittest.main()
