# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""
Artificial Cognitive Computer (ACC) - Proof of Concept (V0.1)
Simulates a 10,000-node DCR network governed by QRA selective activation
vs. a traditional Periodic-Scan Baseline (Whitepaper Section 9).
Author: BOX
License: CC BY 4.0 / MIT
"""

import time
import random
from collections import deque

class DCRNode:
    """Represents an Entity/State node in Dynamic Cognitive Representation."""
    def __init__(self, node_id):
        self.node_id = node_id
        self.state = "NORMAL"
        self.value = 25.0  # Default baseline value (e.g., ambient temp)
        self.history = []  # Preserves history & provenance (DCR principle)
        self.neighbors = []  # Typed relations to other nodes
        self.is_active = False  # QRA default: Quiescent state
        self.activation_threshold = 0.65

    def record_observation(self, value, source, event_time, confidence):
        record_time = time.time()
        # Conflict awareness: detect large deviations without erasing history
        conflict = abs(value - self.value) > 20.0 and confidence < 0.5
        self.history.append({
            "value": value,
            "source": source,
            "event_time": event_time,
            "record_time": record_time,
            "confidence": confidence,
            "conflict_flagged": conflict
        })
        if not conflict:
            self.value = value
            self.state = "ALERT" if value > 60.0 else "NORMAL"


class ACCNetwork:
    """Implements Quiescent Reactive Architecture (QRA) over DCR nodes."""
    def __init__(self, num_nodes=10000, avg_connections=4):
        self.nodes = {i: DCRNode(i) for i in range(num_nodes)}
        self._build_relations(avg_connections)

    def _build_relations(self, avg_connections):
        # Create local clusters/relationships between entities
        num_nodes = len(self.nodes)
        for i in range(num_nodes):
            for offset in range(1, avg_connections + 1):
                neighbor_id = (i + offset) % num_nodes
                self.nodes[i].neighbors.append(neighbor_id)

    def run_qra_event(self, target_node_id, new_value, confidence=0.95, urgency=0.9):
        """
        QRA Operating Cycle:
        Intake -> Threshold Check -> Local Wake-up -> Relevant Propagation -> Stabilization -> Quiescence
        """
        start_time = time.perf_counter()
        operations = 0
        activated_nodes = set()
        unnecessary_wakeups = 0
        max_depth = 0

        # 1. Event Intake & Threshold Check
        operations += 1
        relevance = min(1.0, abs(new_value - self.nodes[target_node_id].value) / 50.0)
        activation_score = (relevance * 0.5) + (urgency * 0.3) + (confidence * 0.2)

        if activation_score < self.nodes[target_node_id].activation_threshold:
            # Below threshold: log/defer without waking up network
            return {
                "active_nodes": 0,
                "active_ratio": 0.0,
                "max_depth": 0,
                "operations": operations,
                "latency_ms": (time.perf_counter() - start_time) * 1000,
                "unnecessary_wakeups": 0
            }

        # 2. Local Wake-up & Semantic Propagation (BFS with attenuation)
        queue = deque([(target_node_id, 0, activation_score)])
        visited = {target_node_id}

        while queue:
            curr_id, depth, signal_strength = queue.popleft()
            node = self.nodes[curr_id]
            
            # Wake up node
            node.is_active = True
            activated_nodes.add(curr_id)
            max_depth = max(max_depth, depth)
            operations += 2  # Context retrieval + state evaluation

            if depth == 0:
                node.record_observation(new_value, "Sensor_Primary", time.time(), confidence)
            else:
                # Neighbor evaluates contextual impact
                if signal_strength < 0.70:
                    unnecessary_wakeups += 1

            # Propagate only if signal remains above threshold (attenuation = 0.8)
            next_signal = signal_strength * 0.80
            if next_signal >= node.activation_threshold and depth < 3:
                for neighbor_id in node.neighbors:
                    operations += 1  # Check relation relevance
                    if neighbor_id not in visited:
                        visited.add(neighbor_id)
                        queue.append((neighbor_id, depth + 1, next_signal))

        # 3. Stabilization & Return to Quiescence
        for node_id in activated_nodes:
            self.nodes[node_id].is_active = False

        latency_ms = (time.perf_counter() - start_time) * 1000
        return {
            "active_nodes": len(activated_nodes),
            "active_ratio": (len(activated_nodes) / len(self.nodes)) * 100,
            "max_depth": max_depth,
            "operations": operations,
            "latency_ms": latency_ms,
            "unnecessary_wakeups": unnecessary_wakeups
        }

    def run_periodic_scan_baseline(self, target_node_id, new_value, confidence=0.95):
        """Traditional Baseline: Examines all 10,000 nodes periodically."""
        start_time = time.perf_counter()
        operations = 0

        # Update target sensor reading
        self.nodes[target_node_id].record_observation(new_value, "Sensor_Primary", time.time(), confidence)

        # System-wide periodic scan across ALL nodes
        for node_id, node in self.nodes.items():
            operations += 2  # Poll state + check threshold
            _ = (node.state == "ALERT")

        latency_ms = (time.perf_counter() - start_time) * 1000
        return {
            "active_nodes": len(self.nodes),
            "active_ratio": 100.0,
            "max_depth": "Full Scan",
            "operations": operations,
            "latency_ms": latency_ms,
            "unnecessary_wakeups": len(self.nodes) - 1
        }


if __name__ == "__main__":
    print("Initializing ACC Simulated Network (10,000 DCR Nodes)...")
    acc = ACCNetwork(num_nodes=10000, avg_connections=4)

    # Inject a localized high-temperature event at Node #402
    print("Injecting critical event at Node #402 (Temp = 75.0°C)...\n")
    
    qra_metrics = acc.run_qra_event(target_node_id=402, new_value=75.0, confidence=0.95, urgency=0.90)
    baseline_metrics = acc.run_periodic_scan_baseline(target_node_id=402, new_value=75.0, confidence=0.95)

    print(f"{'Metric (Whitepaper Sec. 9)':<30} | {'ACC (QRA Selective)':<22} | {'Periodic Scan Baseline':<22}")
    print("-" * 80)
    print(f"{'Active Nodes Count':<30} | {qra_metrics['active_nodes']:<22} | {baseline_metrics['active_nodes']:<22}")
    print(f"{'Active-Node Ratio (%)':<30} | {qra_metrics['active_ratio']:.2f}%{'':<16} | {baseline_metrics['active_ratio']:.2f}%{'':<15}")
    print(f"{'Propagation Depth':<30} | {qra_metrics['max_depth']:<22} | {baseline_metrics['max_depth']:<22}")
    print(f"{'Operations per Event':<30} | {qra_metrics['operations']:<22} | {baseline_metrics['operations']:<22}")
    print(f"{'Response Latency (ms)':<30} | {qra_metrics['latency_ms']:.4f} ms{'':<12} | {baseline_metrics['latency_ms']:.4f} ms{'':<12}")
    print(f"{'Unnecessary Wake-ups':<30} | {qra_metrics['unnecessary_wakeups']:<22} | {baseline_metrics['unnecessary_wakeups']:<22}")
    print(f"{'History & Conflict Preserved':<30} | {'Yes (DCR)':<22} | {'Yes (DCR)':<22}")
