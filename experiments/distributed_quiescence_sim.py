# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Asynchronous actor simulation of credit-based distributed quiescence."""

import asyncio
import math
import random
import time
from dataclasses import dataclass, field


@dataclass
class Message:
    kind: str
    epoch: int
    sender: int | None
    credit: float = 0.0
    sent_at: float = field(default_factory=time.perf_counter)


@dataclass
class EpochState:
    parent: int | None
    original_credit: float
    pending_children: set = field(default_factory=set)
    returned_children: set = field(default_factory=set)
    returned_credit: float = 0.0


class Actor:
    def __init__(self, node_id, neighbors, queues, epoch, seed, root=False):
        self.node_id = node_id
        self.neighbors = neighbors
        self.queues = queues
        self.epoch = epoch
        self.root = root
        self.rng = random.Random(seed + node_id)
        self.seen_epochs = set()
        self.active = None
        self.latencies = []
        self.stop_requested = False
        self.root_returned_credit = None

    async def send(self, target, message):
        await asyncio.sleep(self.rng.uniform(0.00001, 0.00015))
        message.sent_at = time.perf_counter()
        await self.queues[target].put(message)

    async def _return_credit(self, parent, credit):
        if parent is None:
            if not math.isclose(credit, 1.0, rel_tol=0.0, abs_tol=1e-9):
                raise AssertionError(f"root returned credit {credit!r}, expected 1.0")
            self.root_returned_credit = credit
            return
        await self.send(parent, Message("RETURN", self.epoch, self.node_id, credit))

    async def _begin_activation(self, message):
        if message.epoch in self.seen_epochs:
            await self._return_credit(message.sender, message.credit)
            return

        self.seen_epochs.add(message.epoch)
        self.active = EpochState(message.sender, message.credit)
        children = [neighbor for neighbor in self.neighbors if neighbor != message.sender]
        # Each actor uses only its local topology and epoch state. Cyclic arrivals
        # are suppressed at the receiving actor and their credit is returned.
        if not children:
            await self._finish_if_complete()
            return

        self.active.pending_children.update(children)
        child_credit = message.credit / len(children)
        for child in children:
            await self.send(
                child,
                Message("ACTIVATE", self.epoch, self.node_id, child_credit),
            )

    async def _finish_if_complete(self):
        state = self.active
        if state is None or state.returned_children != state.pending_children:
            return
        total = state.returned_credit
        if not math.isclose(total, state.original_credit, rel_tol=0.0, abs_tol=1e-9):
            raise AssertionError(
                f"node {self.node_id} credit mismatch: {total} != {state.original_credit}"
            )
        self.active = None
        await self._return_credit(state.parent, total)

    async def run(self, quiescent):
        while not self.stop_requested:
            message = await self.queues[self.node_id].get()
            try:
                if message.kind == "STOP":
                    self.stop_requested = True
                else:
                    self.latencies.append(time.perf_counter() - message.sent_at)
                    if message.epoch != self.epoch:
                        continue
                    if message.kind in ("START", "ACTIVATE"):
                        await self._begin_activation(message)
                    elif message.kind == "RETURN" and self.active is not None:
                        if message.sender not in self.active.pending_children:
                            raise AssertionError("credit return from an untracked child")
                        if message.sender in self.active.returned_children:
                            raise AssertionError("duplicate child credit return")
                        self.active.returned_children.add(message.sender)
                        self.active.returned_credit += message.credit
                        await self._finish_if_complete()
                    if self.root and self.root_returned_credit is not None:
                        quiescent.set_result(True)
            finally:
                self.queues[self.node_id].task_done()


async def simulate_quiescence(node_count=1_000, seed=42, epoch=1, timeout=30.0):
    """Run one epoch on a cyclic ring; return protocol invariants and latency data."""
    if node_count < 3:
        raise ValueError("node_count must be at least 3 for a cyclic graph")
    queues = [asyncio.Queue() for _ in range(node_count)]
    # Bidirectional ring: every actor has a cycle and at most two local neighbors.
    neighbors = [
        sorted({(node - 1) % node_count, (node + 1) % node_count})
        for node in range(node_count)
    ]
    actors = [
        Actor(i, neighbors[i], queues, epoch, seed, root=(i == 0))
        for i in range(node_count)
    ]
    quiescent = asyncio.get_running_loop().create_future()
    tasks = [
        asyncio.create_task(actor.run(quiescent), name=f"actor-{actor.node_id}")
        for actor in actors
    ]
    await queues[0].put(Message("START", epoch, None, 1.0))
    try:
        await asyncio.wait_for(quiescent, timeout=timeout)
    except asyncio.TimeoutError as error:
        raise AssertionError("distributed quiescence timed out (deadlock/livelock)") from error

    # Root completion follows all direct-child credit returns; actors now have no
    # in-flight protocol work and are stopped through their own message queues.
    if not math.isclose(actors[0].root_returned_credit, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise AssertionError("root credit did not conserve the initial unit")
    if any(not queue.empty() for queue in queues):
        raise AssertionError("quiescence detected while a node queue was non-empty")
    for queue in queues:
        await queue.put(Message("STOP", epoch, None))
    await asyncio.gather(*tasks)
    await asyncio.gather(*(queue.join() for queue in queues))
    if any(not queue.empty() for queue in queues):
        raise AssertionError("node message queue remained non-empty after quiescence")
    if any(actor.active is not None for actor in actors):
        raise AssertionError("an actor retained active epoch work after quiescence")

    latencies = [latency for actor in actors for latency in actor.latencies]
    return {
        "node_count": node_count,
        "epoch": epoch,
        "root_returned_credit": actors[0].root_returned_credit,
        "quiescence_detected": True,
        "queues_empty": True,
        "deadlocks": 0,
        "livelocks": 0,
        "messages_processed": len(latencies),
        "mean_message_latency_ms": 1_000.0 * sum(latencies) / len(latencies) if latencies else 0.0,
        "max_message_latency_ms": 1_000.0 * max(latencies) if latencies else 0.0,
    }


def main():
    result = asyncio.run(simulate_quiescence())
    print("=== Asynchronous Distributed Quiescence Simulation ===")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
