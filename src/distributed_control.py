# Copyright (c) 2026 BOX
# SPDX-License-Identifier: Apache-2.0

"""Deduplication and distributed termination primitives for ACC."""

import math
from dataclasses import dataclass
from threading import RLock
from typing import Hashable, Iterable


def bloom_false_positive_probability(m: int, k: int, n: int) -> float:
    """Return (1 - exp(-k*n/m))**k for a binary Bloom filter."""
    if m <= 0 or k <= 0 or n < 0:
        raise ValueError("m and k must be positive and n must be non-negative")
    return (1.0 - math.exp(-k * n / m)) ** k


class ExactTokenLedger:
    """Exact, bounded-by-epoch deduplication for critical events."""

    def __init__(self) -> None:
        self._seen: set[tuple[Hashable, Hashable]] = set()
        self._lock = RLock()

    def accept(self, epoch: Hashable, token: Hashable) -> bool:
        with self._lock:
            key = (epoch, token)
            if key in self._seen:
                return False
            self._seen.add(key)
            return True

    def clear_epoch(self, epoch: Hashable) -> None:
        with self._lock:
            self._seen = {key for key in self._seen if key[0] != epoch}

    def __len__(self) -> int:
        with self._lock:
            return len(self._seen)


@dataclass
class TerminationLocalState:
    node_id: Hashable
    epoch: int
    active_events: int = 0
    in_flight_messages: int = 0
    queue_depth: int = 0
    credit_held: float = 0.0

    @property
    def quiescent(self) -> bool:
        return self.active_events == 0 and self.in_flight_messages == 0 and self.queue_depth == 0


class DistributedTerminationTracker:
    """Tracks local activity plus in-flight and queued work without a central scan."""

    def __init__(self, node_ids: Iterable[Hashable], epoch: int = 1) -> None:
        self.epoch = epoch
        self.nodes = {
            node_id: TerminationLocalState(node_id=node_id, epoch=epoch)
            for node_id in node_ids
        }
        self._root_credit = 1.0

    def begin_event(self, node_id: Hashable, credit: float = 1.0) -> None:
        state = self.nodes[node_id]
        state.active_events += 1
        state.credit_held += credit

    def send_message(self, sender: Hashable, receiver: Hashable, credit: float = 1.0) -> None:
        sender_state = self.nodes[sender]
        receiver_state = self.nodes[receiver]
        if sender_state.credit_held + 1e-12 < credit:
            raise AssertionError("sender does not hold enough credit")
        sender_state.credit_held -= credit
        receiver_state.credit_held += credit
        sender_state.in_flight_messages += 1
        receiver_state.queue_depth += 1

    def dequeue_message(self, receiver: Hashable) -> None:
        state = self.nodes[receiver]
        if state.queue_depth <= 0:
            raise AssertionError("cannot dequeue a message from an empty queue")
        state.queue_depth -= 1

    def acknowledge_message(
        self, sender: Hashable, receiver: Hashable, credit: float = 1.0
    ) -> None:
        sender_state = self.nodes[sender]
        receiver_state = self.nodes[receiver]
        if sender_state.in_flight_messages <= 0:
            raise AssertionError("cannot acknowledge a message that was not in flight")
        if receiver_state.credit_held + 1e-12 < credit:
            raise AssertionError("receiver does not hold the acknowledged credit")
        sender_state.in_flight_messages -= 1
        receiver_state.credit_held -= credit
        sender_state.credit_held += credit

    def finish_event(self, node_id: Hashable, credit: float | None = None) -> float:
        state = self.nodes[node_id]
        if state.active_events <= 0:
            raise AssertionError("cannot finish an event that is not active")
        returned = state.credit_held if credit is None else credit
        state.active_events -= 1
        state.credit_held -= returned
        if state.credit_held < -1e-12:
            raise AssertionError("node returned more credit than it held")
        return returned

    def globally_quiescent(self) -> bool:
        if any(not state.quiescent for state in self.nodes.values()):
            return False
        credit = sum(state.credit_held for state in self.nodes.values())
        return math.isclose(credit, 0.0, rel_tol=0.0, abs_tol=1e-12)
