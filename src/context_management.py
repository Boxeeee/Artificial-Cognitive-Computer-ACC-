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
        self._snapshots: dict[str | int, ContextSnapshot] = {}
        self._versions: dict[str | int, int] = {}

    def save(self, snapshot: ContextSnapshot) -> ContextSnapshot:
        with self._lock:
            next_version = self._versions.get(snapshot.node_id, 0) + 1
            saved = deepcopy(snapshot)
            saved.version = next_version
            self._snapshots[snapshot.node_id] = saved
            self._versions[snapshot.node_id] = next_version
            return deepcopy(saved)

    def restore(self, node_id: str | int) -> ContextSnapshot | None:
        with self._lock:
            snapshot = self._snapshots.get(node_id)
            return deepcopy(snapshot) if snapshot is not None else None

    def suspend(self, snapshot: ContextSnapshot) -> ContextSnapshot:
        snapshot.pending_events = list(snapshot.pending_events)
        return self.save(snapshot)

    def resume(self, node_id: str | int) -> tuple[ContextSnapshot | None, list[dict[str, Any]]]:
        with self._lock:
            snapshot = self._snapshots.get(node_id)
            if snapshot is None:
                return None, []
            replay = deepcopy(snapshot.pending_events)
            resumed = deepcopy(snapshot)
            resumed.pending_events = []
            next_version = self._versions.get(node_id, 0) + 1
            resumed.version = next_version
            self._snapshots[node_id] = resumed
            self._versions[node_id] = next_version
            return deepcopy(resumed), replay

    def enqueue_pending(self, node_id: str | int, events: Iterable[dict[str, Any]]) -> ContextSnapshot:
        with self._lock:
            snapshot = deepcopy(
                self._snapshots.get(node_id) or ContextSnapshot(node_id=node_id, epoch=0)
            )
            snapshot.pending_events.extend(deepcopy(list(events)))
            next_version = self._versions.get(node_id, 0) + 1
            snapshot.version = next_version
            self._snapshots[node_id] = deepcopy(snapshot)
            self._versions[node_id] = next_version
            return deepcopy(snapshot)

    def discard(self, node_id: str | int) -> None:
        with self._lock:
            self._snapshots.pop(node_id, None)
            self._versions.pop(node_id, None)
