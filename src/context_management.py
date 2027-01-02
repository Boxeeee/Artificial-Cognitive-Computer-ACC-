# Copyright (c) 2026 BOX
# SPDX-License-Identifier: Apache-2.0

"""Node context and event-journal management for ACC."""

from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Iterable


@dataclass
class ContextSnapshot:
    node_id: str | int
    epoch: int
    active_state: dict[str, Any] = field(default_factory=dict)
    short_term: dict[str, Any] = field(default_factory=dict)
    long_term: dict[str, Any] = field(default_factory=dict)
    pending_events: list[dict[str, Any]] = field(default_factory=list)
    version: int = 0


class ContextStore:
    """Thread-safe versioned snapshots with lossless pending-event replay."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._history: dict[str | int, list[ContextSnapshot]] = {}
        self._closed: set[str | int] = set()
        self._seen: dict[str | int, set] = {}

    def _current(self, node_id):
        if node_id in self._closed or node_id not in self._history:
            return None
        return self._history[node_id][-1]

    def _append(self, snapshot: ContextSnapshot) -> ContextSnapshot:
        versions = self._history.setdefault(snapshot.node_id, [])
        saved = deepcopy(snapshot)
        saved.version = len(versions) + 1
        versions.append(saved)
        return deepcopy(saved)

    def save(self, snapshot: ContextSnapshot) -> ContextSnapshot:
        """snapshot.version must be the version it was based on (0 for a new context)."""
        with self._lock:
            if snapshot.node_id in self._closed:
                raise ValueError("context is closed; its ID is not reused")
            base = len(self._history.get(snapshot.node_id, ()))
            if snapshot.version != base:
                raise ValueError(f"stale update: based on {snapshot.version}, current is {base}")
            seen = self._seen.setdefault(snapshot.node_id, set())
            seen.update(e["event_id"] for e in snapshot.pending_events if "event_id" in e)
            return self._append(snapshot)

    def restore(self, node_id: str | int, version: int | None = None) -> ContextSnapshot | None:
        with self._lock:
            if version is None:
                return deepcopy(self._current(node_id))
            versions = self._history.get(node_id, [])
            return deepcopy(versions[version - 1]) if 0 < version <= len(versions) else None

    def suspend(self, snapshot: ContextSnapshot) -> ContextSnapshot:
        snapshot.pending_events = list(snapshot.pending_events)
        return self.save(snapshot)

    def resume(self, node_id: str | int) -> tuple[ContextSnapshot | None, list[dict[str, Any]]]:
        with self._lock:
            current = self._current(node_id)
            if current is None:
                return None, []
            replay = deepcopy(current.pending_events)
            resumed = deepcopy(current)
            resumed.pending_events = []
            return self._append(resumed), replay

    def enqueue_pending(self, node_id: str | int, events: Iterable[dict[str, Any]]) -> ContextSnapshot:
        """Append events in order; an event_id already queued or replayed is ignored."""
        with self._lock:
            if node_id in self._closed:
                raise ValueError("context is closed; its ID is not reused")
            snapshot = deepcopy(self._current(node_id) or ContextSnapshot(node_id=node_id, epoch=0))
            seen = self._seen.setdefault(node_id, set())
            for event in deepcopy(list(events)):
                if "event_id" in event:
                    if event["event_id"] in seen:
                        continue
                    seen.add(event["event_id"])
                snapshot.pending_events.append(event)
            return self._append(snapshot)

    def discard(self, node_id: str | int) -> None:
        """Close the context. History stays readable by version."""
        with self._lock:
            self._closed.add(node_id)
