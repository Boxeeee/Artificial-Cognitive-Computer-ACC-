"""ACC core: C-00 v0.3.0 core profile and C-01 v0.1.0 memory and conflict rules. In-memory, single process, not durable."""
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum

Kind = Enum("Kind", "OBSERVATION HYPOTHESIS INFERENCE ACCEPTED")
State = Enum("State", "PRESENT NULL UNKNOWN MISSING INVALID UNAVAILABLE EMPTY")
Status = Enum("Status", "ALARM NORMAL UNKNOWN CONFLICT")


def new_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex}"


@dataclass(frozen=True)
class Event:
    session_id: str
    entity_id: str
    prop: str
    occurred_at: float                  # seconds, source clock
    source: str
    value: object = None
    unit: str = ""
    state: State = State.PRESENT
    kind: Kind = Kind.OBSERVATION
    declared_confidence: float = None   # untrusted: stored, never used to decide
    event_id: str = field(default_factory=lambda: new_id("evt"))


@dataclass(frozen=True)
class Message:
    session_id: str
    sender: str
    events: tuple
    message_id: str = field(default_factory=lambda: new_id("msg"))


@dataclass(frozen=True)
class Record:
    message_id: str
    event: Event
    received_at: float
    recorded_at: float
    outcome: str
    assessed_confidence: float
    message: Message


@dataclass(frozen=True)
class Resolution:
    entity_id: str
    prop: str
    winner_event_id: str
    by: str
    reason: str
    at: float


class Store:
    def __init__(self, assess=lambda source: 0.0, min_confidence=0.8):
        """assess(source) is the receiver's own confidence in a source, in [0, 1]."""
        self.assess, self.min_confidence = assess, min_confidence
        self._log = []                  # append-only: records and resolutions
        self._messages, self._events = {}, {}
        self._props, self._current, self._alarm, self._conflicts = {}, {}, set(), {}

    @property
    def log(self):
        return tuple(self._log)

    def register(self, entity_id, prop, unit, threshold, tolerance=None, window=0.0):
        if (entity_id, prop) in self._props:
            raise ValueError("already registered; replay needs a fixed configuration")
        if not unit:
            raise ValueError("a physical property needs a unit")
        self._props[entity_id, prop] = (unit, threshold, tolerance, window)

    def receive(self, message, now):
        """Apply a message and return one outcome per event. Retries have no effect."""
        seen = self._messages.get(message.message_id)
        if seen is None:
            self._messages[message.message_id] = message
        outcomes = []
        for event in message.events:
            confidence = self.assess(event.source)
            if not 0.0 <= confidence <= 1.0:
                raise ValueError("assessed confidence must be in [0, 1]")
            if seen is not None:
                outcome = "duplicate_message" if seen == message else "message_id_reused"
            elif event.event_id in self._events:
                same = self._events[event.event_id] == event
                outcome = "duplicate_event" if same else "event_id_reused"
            else:
                self._events[event.event_id] = event
                outcome = self._apply(event, confidence)
            self._log.append(Record(message.message_id, event, now, now, outcome,
                                    confidence, message))
            outcomes.append(outcome)
        return outcomes

    def _apply(self, e, confidence):
        key = (e.entity_id, e.prop)
        if key not in self._props:
            return "rejected_unregistered"
        unit, threshold, tolerance, window = self._props[key]
        if e.kind not in (Kind.OBSERVATION, Kind.ACCEPTED):
            return "logged_not_observed"
        old = self._current.get(key)
        late = old is not None and e.occurred_at < old[0].occurred_at
        if e.state is not State.PRESENT:
            if not late:
                self._current[key] = (e, confidence)
            return "missing" if e.state is State.MISSING else "not_present"
        v = e.value
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return "invalid"
        if e.unit != unit:
            return "rejected_unit"
        if late:
            return "stale"
        trusted = confidence >= self.min_confidence
        if key in self._conflicts:
            self._conflicts[key].append(e.event_id)
            if v >= threshold:
                self._alarm.add(key)                   # C01-CNF-001 also during a conflict
            return "quarantined"
        if (tolerance is not None and old and old[0].state is State.PRESENT
                and old[0].source != e.source
                and e.occurred_at - old[0].occurred_at <= window
                and abs(old[0].value - v) > tolerance):
            old_trusted = old[1] >= self.min_confidence
            dangerous = max(v, old[0].value) >= threshold
            if dangerous or (trusted and old_trusted):  # C01-CNF-001, CNF-002
                self._conflicts[key] = [old[0].event_id, e.event_id]
                if dangerous:
                    self._alarm.add(key)
                return "quarantined"
            if old_trusted:                             # C01-CNF-003
                return "noted_untrusted"
        self._current[key] = (e, confidence)
        if v >= threshold:
            self._alarm.add(key)                       # any valid reading may raise
        elif confidence >= self.min_confidence:
            self._alarm.discard(key)                   # only a trusted one may clear
        return "accepted"

    def status(self, entity_id, prop):
        key = (entity_id, prop)
        if key in self._alarm:
            return Status.ALARM
        if key in self._conflicts:
            return Status.CONFLICT
        current = self._current.get(key)
        if current is None or current[0].state is not State.PRESENT:
            return Status.UNKNOWN
        return Status.NORMAL if current[1] >= self.min_confidence else Status.UNKNOWN

    def value(self, entity_id, prop):
        """Current value, or None while unknown, missing or in conflict."""
        key = (entity_id, prop)
        current = self._current.get(key)
        if key in self._conflicts or current is None or current[0].state is not State.PRESENT:
            return None
        return current[0].value

    def conflict(self, entity_id, prop):
        return tuple(self._conflicts.get((entity_id, prop), ()))

    def resolve(self, entity_id, prop, winner_event_id, by, reason, at):
        """Explicit, recorded resolution. It picks a value but never clears an alarm."""
        if not by or not reason:
            raise ValueError("a resolution needs who and why")
        if winner_event_id not in self._conflicts.get((entity_id, prop), ()):
            raise ValueError("winner must be one of the conflicting events")
        entry = Resolution(entity_id, prop, winner_event_id, by, reason, at)
        self._resolve(entry)
        self._log.append(entry)

    def _resolve(self, r):
        key = (r.entity_id, r.prop)
        del self._conflicts[key]
        winner = self._events[r.winner_event_id]
        confidence = next(x.assessed_confidence for x in self._log
                          if isinstance(x, Record) and x.event.event_id == r.winner_event_id)
        self._current[key] = (winner, confidence)

    def rebuild(self):
        """A new store replayed from the journal, using the confidences assessed at receipt."""
        other = Store(self.assess, self.min_confidence)
        other._props = dict(self._props)
        for entry in self._log:
            if isinstance(entry, Resolution):
                other._resolve(entry)
            else:
                other._messages.setdefault(entry.message_id, entry.message)
                if not entry.outcome.startswith(("duplicate", "message_id", "event_id")):
                    other._events[entry.event.event_id] = entry.event
                    other._apply(entry.event, entry.assessed_confidence)
            other._log.append(entry)
        return other

    def snapshot(self):
        """Current state, for comparing a store with its replay."""
        return (dict(self._current), set(self._alarm),
                {k: tuple(v) for k, v in self._conflicts.items()})
