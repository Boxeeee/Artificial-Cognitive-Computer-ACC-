# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""
Artificial Cognitive Computer (ACC) - Fair Benchmark & Formal Verification Suite (V1.3)
Addresses peer-review requirements:
1. Fair Baseline: Compares ACC against a Standard Event-Driven Queue (not just Periodic Scan).
2. Formal Math Alignment: Implements semantic relation weights (w_ij) and a centralized
   credit-conservation check; this is not a distributed termination-detection protocol.
3. Lossless History: Assigns unique sequence IDs so identical readings are never overwritten.
Author: BOX
"""

import time
import json
import random
from collections import deque

class HardenedDCRNode:
    """DCR Node with lossless Dual-Time history, relation weights, and conflict quarantine."""
    def __init__(self, node_id):
        self.node_id = node_id
        self.current_value = 25.0
        self.history = []
        self.event_log = []
        self.neighbors = {}  # {neighbor_id: semantic_weight w_ij}
        self.activation_threshold = 0.65

    def ingest_event(self, value, source, event_time, confidence):
        record_time = time.time()
        seq_id = len(self.history) + 1
        is_conflict = (abs(value - self.current_value) > 25.0) and (confidence < 0.60)
        
        entry = {
            "seq_id": seq_id,
            "value": value,
            "source": source,
            "event_time": event_time,
            "record_time": record_time,
            "confidence": confidence,
            "conflict_flagged": is_conflict
        }
        self.history.append(entry)
        self.history.sort(key=lambda x: (x["event_time"], x["seq_id"]))

        if not is_conflict:
            valid_events = [e for e in self.history if not e["conflict_flagged"]]
            if valid_events:
                self.current_value = valid_events[-1]["value"]
        return is_conflict

class ACCBenchmarkEngine:
    def __init__(self, num_nodes=10000, degree=4):
        self.num_nodes = num_nodes
        self.nodes = {i: HardenedDCRNode(i) for i in range(num_nodes)}
        random.seed(42)
        for i in range(num_nodes):
            for d in range(1, degree + 1):
                nb = (i + d) % num_nodes
                # Assign semantic coupling weight w_ij in [0.7, 1.0]
                self.nodes[i].neighbors[nb] = round(random.uniform(0.70, 1.0), 2)

    def process_acc_batch(self, events):
        """ACC PoC with centralized credit-conservation accounting."""
        total_ops = 0
        total_wakeups = 0
        conflicts_caught = 0
        credit_checks_passed = 0

        for ev in events:
            node_id = ev["node_id"]
            val, conf, urg, ev_time = ev["value"], ev["confidence"], ev["urgency"], ev["event_time"]

            # 1. Edge Threshold Gate
            total_ops += 1
            relevance = min(1.0, abs(val - self.nodes[node_id].current_value) / 50.0)
            score = (relevance * 0.5) + (urg * 0.3) + (conf * 0.2)
            woke = score >= self.nodes[node_id].activation_threshold
            self.nodes[node_id].event_log.append({
                "value": val,
                "source": ev["source"],
                "event_time": ev_time,
                "record_time": time.time(),
                "confidence": conf,
                "urgency": urg,
                "woke": woke
            })

            if not woke:
                credit_checks_passed += 1
                continue

            # 2. Credit-Based Distributed Propagation (Initial credit = 1.0)
            returned_credit = 0.0
            queue = deque([(node_id, 0, score, 1.0)])
            visited = {node_id}

            while queue:
                curr_id, depth, sig, credit = queue.popleft()
                total_wakeups += 1
                total_ops += 2

                if depth == 0:
                    conflict = self.nodes[curr_id].ingest_event(val, ev["source"], ev_time, conf)
                    if conflict:
                        conflicts_caught += 1
                        returned_credit += credit
                        break

                # Determine eligible neighbors using semantic weights w_ij
                eligible = []
                for nb, w_ij in self.nodes[curr_id].neighbors.items():
                    total_ops += 1
                    next_sig = sig * 0.80 * w_ij
                    if next_sig >= self.nodes[curr_id].activation_threshold and depth < 2 and nb not in visited:
                        eligible.append((nb, next_sig))

                if not eligible:
                    returned_credit += credit
                else:
                    child_credit = credit / len(eligible)
                    for nb, next_sig in eligible:
                        visited.add(nb)
                        queue.append((nb, depth + 1, next_sig, child_credit))

            # Check that this centralized simulation returned the event's full credit.
            if abs(returned_credit - 1.0) < 1e-9:
                credit_checks_passed += 1

        return {
            "acc_ops": total_ops,
            "acc_wakeups": total_wakeups,
            "conflicts_caught": conflicts_caught,
            "credit_conservation_check": f"{credit_checks_passed}/{len(events)}"
        }

    def process_standard_event_driven(self, events):
        """Strong Fair Baseline: Standard Event-Driven Queue (no QRA threshold or CP quarantine)."""
        total_ops = 0
        total_wakeups = 0

        for ev in events:
            node_id = ev["node_id"]
            # Wakes target node + direct neighbors on every event arrival
            queue = deque([(node_id, 0)])
            visited = {node_id}
            while queue:
                curr_id, depth = queue.popleft()
                total_wakeups += 1
                total_ops += 2
                if depth == 0:
                    self.nodes[curr_id].ingest_event(ev["value"], ev["source"], ev["event_time"], ev["confidence"])
                if depth < 2:
                    for nb in self.nodes[curr_id].neighbors:
                        total_ops += 1
                        if nb not in visited:
                            visited.add(nb)
                            queue.append((nb, depth + 1))

        return {"edq_ops": total_ops, "edq_wakeups": total_wakeups}

def generate_workloads():
    random.seed(42)
    now = time.time()
    sparse = [{"node_id": random.randint(0, 9999), "value": 78.0, "confidence": 0.95, "urgency": 0.90, "event_time": now + i, "source": "Primary"} for i in range(20)]
    noisy = [{"node_id": random.randint(0, 9999), "value": random.uniform(24.0, 29.0), "confidence": 0.80, "urgency": 0.20, "event_time": now + i * 0.1, "source": "Ambient"} for i in range(500)]
    bursty = [{"node_id": random.randint(0, 9999), "value": 85.0, "confidence": 0.92, "urgency": 0.95, "event_time": now, "source": "Grid"} for _ in range(300)]
    adversarial = [{"node_id": i % 50, "value": 120.0, "confidence": 0.30, "urgency": 0.95, "event_time": now - random.uniform(10, 60), "source": "Untrusted"} for i in range(50)]
    return {"1_Sparse (20)": sparse, "2_Noisy (500)": noisy, "3_Bursty (300)": bursty, "4_Adversarial (50)": adversarial}

if __name__ == "__main__":
    print("=== ACC Fair Comparison: ACC vs. Standard Event-Driven Queue (10,000 Nodes, Seed=42) ===\n")
    workloads = generate_workloads()
    report = {}

    header = f"{'Workload':<20} | {'ACC Ops':<9} | {'Std EDQ Ops':<12} | {'Saved vs EDQ':<13} | {'Credit check'}"
    print(header)
    print("-" * len(header))

    for name, events in workloads.items():
        acc_net = ACCBenchmarkEngine(num_nodes=10000)
        edq_net = ACCBenchmarkEngine(num_nodes=10000)

        acc_res = acc_net.process_acc_batch(events)
        edq_res = edq_net.process_standard_event_driven(events)

        saved_vs_edq = (1 - (acc_res["acc_ops"] / edq_res["edq_ops"])) * 100
        report[name] = {**acc_res, **edq_res, "saved_vs_edq_pct": round(saved_vs_edq, 2)}

        print(f"{name:<20} | {acc_res['acc_ops']:<9} | {edq_res['edq_ops']:<12} | {saved_vs_edq:>11.2f}% | {acc_res['credit_conservation_check']}")

    with open("benchmark_results.json", "w") as f:
        json.dump(report, f, indent=4)
