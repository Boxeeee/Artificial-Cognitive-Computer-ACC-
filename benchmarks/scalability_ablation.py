# Copyright (c) 2026 BOX
# SPDX-License-Identifier: Apache-2.0

"""Deterministic synthetic scalability and ablation study."""

import json
import random


NODE_COUNTS = (4, 8, 16, 32, 64, 128)


def run_variant(node_count, degree, events, mode):
    rng = random.Random(2027)
    wakeups = 0
    operations = 0
    memory_reads = 0
    duplicates = set()
    for event_index, event in enumerate(events):
        token = (event_index % max(1, len(events) // 10), event["node"])
        if mode == "no_deduplication":
            duplicate = False
        else:
            duplicate = token in duplicates
            duplicates.add(token)
        if duplicate:
            operations += 1
            continue
        if mode == "no_qra":
            operations += node_count * 2
            wakeups += node_count
        elif mode == "no_memory_optimization":
            operations += 3
            memory_reads += 3
            target = event["node"] % node_count
            if event["urgency"] >= 0.65:
                reachable = min(node_count, 1 + degree)
                operations += reachable
                wakeups += reachable
                _ = target
        else:
            operations += 1
            memory_reads += 1
            target = event["node"] % node_count
            if event["urgency"] >= 0.65:
                reachable = min(node_count, 1 + degree)
                operations += reachable
                wakeups += reachable
                _ = target
    return {
        "node_count": node_count,
        "mode": mode,
        "logical_operations": operations,
        "wakeups": wakeups,
        "memory_reads": memory_reads,
        "events": len(events),
    }


def run_study():
    report = {"node_counts": list(NODE_COUNTS), "results": []}
    for node_count in NODE_COUNTS:
        events = [
            {"node": index % node_count, "urgency": 0.90 if index % 7 == 0 else 0.30}
            for index in range(1000)
        ]
        for mode in ("full_acc", "no_qra", "no_deduplication", "no_memory_optimization"):
            report["results"].append(run_variant(node_count, 4, events, mode))
    return report


def main():
    print(json.dumps(run_study(), indent=2))


if __name__ == "__main__":
    main()
