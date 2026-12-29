"""
Artificial Cognitive Computer (ACC) - Stress & Benchmark Suite (V0.2)
Evaluates ACC (DCR + CP + QRA) against a Periodic-Scan Baseline across
four rigorous workload regimes defined in Whitepaper Section 9:
1. Sparse Workload (Rare critical events)
2. Noisy Workload (High volume of low-confidence/sub-threshold fluctuations)
3. Bursty Workload (Simultaneous spike of localized alerts)
4. Adversarial & Late-Arriving Events (Dual-time ordering & conflict rejection)
Author: BOX
"""

import time
import json
import random
from collections import deque

class HardenedDCRNode:
    """DCR Node supporting Dual-Time sorting and Conflict Awareness."""
    def __init__(self, node_id):
        self.node_id = node_id
        self.baseline_value = 25.0
        self.current_value = 25.0
        self.history = []  # Sorted by event_time (Dual-Time preservation)
        self.neighbors = []
        self.activation_threshold = 0.65

    def ingest_event(self, value, source, event_time, confidence):
        record_time = time.time()
        # Detect adversarial/faulty spike (large deviation + low confidence)
        is_conflict = (abs(value - self.current_value) > 25.0) and (confidence < 0.60)
        
        entry = {
            "value": value,
            "source": source,
            "event_time": event_time,
            "record_time": record_time,
            "confidence": confidence,
            "conflict_flagged": is_conflict
        }
        self.history.append(entry)
        # Maintain chronological truth regardless of late arrival
        self.history.sort(key=lambda x: x["event_time"])

        if not is_conflict:
            # Update current state only from the chronologically latest valid event
            valid_events = [e for e in self.history if not e["conflict_flagged"]]
            if valid_events:
                self.current_value = valid_events[-1]["value"]
        return is_conflict

class ACCBenchmarkEngine:
    def __init__(self, num_nodes=10000, degree=4):
        self.num_nodes = num_nodes
        self.nodes = {i: HardenedDCRNode(i) for i in range(num_nodes)}
        for i in range(num_nodes):
            for d in range(1, degree + 1):
                self.nodes[i].neighbors.append((i + d) % num_nodes)

    def process_acc_batch(self, events):
        """Processes a batch of events using QRA selective wake-up and CP evaluation."""
        start_time = time.perf_counter()
        total_ops = 0
        total_wakeups = 0
        conflicts_caught = 0

        for ev in events:
            node_id = ev["node_id"]
            val = ev["value"]
            conf = ev["confidence"]
            urg = ev["urgency"]
            ev_time = ev["event_time"]

            # 1. QRA Intake & Threshold Gate
            total_ops += 1
            relevance = min(1.0, abs(val - self.nodes[node_id].current_value) / 50.0)
            score = (relevance * 0.5) + (urg * 0.3) + (conf * 0.2)

            if score < self.nodes[node_id].activation_threshold:
                # Filtered out at edge without waking cognitive region
                continue

            # 2. Local Wake-up & Semantic Propagation
            queue = deque([(node_id, 0, score)])
            visited = {node_id}

            while queue:
                curr_id, depth, sig = queue.popleft()
                total_wakeups += 1
                total_ops += 2  # Retrieve context + evaluate

                if depth == 0:
                    conflict = self.nodes[curr_id].ingest_event(val, ev["source"], ev_time, conf)
                    if conflict:
                        conflicts_caught += 1
                        # CP Evaluation blocks propagation of adversarial/untrusted spikes
                        break

                next_sig = sig * 0.78
                if next_sig >= self.nodes[curr_id].activation_threshold and depth < 2:
                    for nb in self.nodes[curr_id].neighbors:
                        total_ops += 1
                        if nb not in visited:
                            visited.add(nb)
                            queue.append((nb, depth + 1, next_sig))

        latency_ms = (time.perf_counter() - start_time) * 1000
        avg_active_pct = (total_wakeups / (self.num_nodes * max(1, len(events)))) * 100
        return {
            "acc_ops": total_ops,
            "acc_wakeups": total_wakeups,
            "avg_active_node_pct": round(avg_active_pct, 4),
            "conflicts_caught": conflicts_caught,
            "acc_latency_ms": round(latency_ms, 3)
        }

    def process_periodic_baseline(self, events):
        """Simulates periodic full-system polling across all events."""
        start_time = time.perf_counter()
        total_ops = 0

        for ev in events:
            self.nodes[ev["node_id"]].ingest_event(
                ev["value"], ev["source"], ev["event_time"], ev["confidence"]
            )
            # Periodic scan polls every node in the network
            for n in self.nodes.values():
                total_ops += 2
                _ = n.current_value > 60.0

        latency_ms = (time.perf_counter() - start_time) * 1000
        return {
            "baseline_ops": total_ops,
            "baseline_wakeups": self.num_nodes * len(events),
            "baseline_latency_ms": round(latency_ms, 3)
        }

def generate_workloads():
    random.seed(42)  # Fixed seed for strict scientific reproducibility
    now = time.time()

    # 1. Sparse: 20 rare critical alerts
    sparse = [
        {"node_id": random.randint(0, 9999), "value": 78.0, "confidence": 0.95,
         "urgency": 0.90, "event_time": now + i, "source": "Primary_Sensor"}
        for i in range(20)
    ]

    # 2. Noisy: 500 minor fluctuations (below activation threshold)
    noisy = [
        {"node_id": random.randint(0, 9999), "value": random.uniform(24.0, 29.0), "confidence": 0.80,
         "urgency": 0.20, "event_time": now + i * 0.1, "source": "Ambient_Sensor"}
        for i in range(500)
    ]

    # 3. Bursty: 300 simultaneous critical spikes
    bursty = [
        {"node_id": random.randint(0, 9999), "value": 85.0, "confidence": 0.92,
         "urgency": 0.95, "event_time": now, "source": "Grid_Monitor"}
        for _ in range(300)
    ]

    # 4. Adversarial & Late-Arriving: 50 conflicting/spoofed spikes + out-of-order timestamps
    adversarial = [
        {"node_id": i % 50, "value": 120.0, "confidence": 0.30,
         "urgency": 0.95, "event_time": now - random.uniform(10, 60), "source": "Untrusted_Node"}
        for i in range(50)
    ]

    return {
        "1_Sparse_Events (20)": sparse,
        "2_Noisy_Stream (500)": noisy,
        "3_Bursty_Traffic (300)": bursty,
        "4_Adversarial_Late (50)": adversarial
    }

if __name__ == "__main__":
    print("Running ACC Rigorous Benchmark Suite (10,000 Nodes, Seed=42)...\n")
    workloads = generate_workloads()
    report = {}

    header = f"{'Workload Regime':<25} | {'ACC Ops':<10} | {'Baseline Ops':<13} | {'Ops Saved':<10} | {'Active %':<9} | {'Conflicts Blocked'}"
    print(header)
    print("-" * len(header))

    for name, events in workloads.items():
        # Fresh network per workload for fair isolation
        acc_net = ACCBenchmarkEngine(num_nodes=10000)
        base_net = ACCBenchmarkEngine(num_nodes=10000)

        acc_res = acc_net.process_acc_batch(events)
        base_res = base_net.process_periodic_baseline(events)

        ops_saved_pct = (1 - (acc_res["acc_ops"] / base_res["baseline_ops"])) * 100
        report[name] = {**acc_res, **base_res, "ops_saved_pct": round(ops_saved_pct, 2)}

        print(f"{name:<25} | {acc_res['acc_ops']:<10} | {base_res['baseline_ops']:<13} | "
              f"{ops_saved_pct:>8.2f}% | {acc_res['avg_active_node_pct']:>7.3f}% | {acc_res['conflicts_caught']}")

    with open("benchmark_results.json", "w") as f:
        json.dump(report, f, indent=4)

    print("\n[Done] Reproducible metrics saved to 'benchmark_results.json'.")
