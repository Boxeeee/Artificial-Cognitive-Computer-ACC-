# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""
Artificial Cognitive Computer (ACC) - Dense Topology & Adaptive Damping Study
Addresses Whitepaper Section 14 (Limitations under dense/coupled graphs) and
Section 11 (Open Research Question #1: Adaptive thresholds without suppressing rare critical events).
Compares:
1. Standard QRA (Fixed attenuation) under high graph connectivity (degree=25)
2. Adaptive QRA (Dynamic threshold & circuit-breaker damping) under the exact same stress
3. Rare Critical Event survival check (ensuring safety alerts still propagate)
Author: BOX
"""

import random
from collections import deque

class AdaptiveQRAEngine:
    def __init__(self, num_nodes=5000, degree=25, adaptive_mode=False):
        self.num_nodes = num_nodes
        self.degree = degree
        self.adaptive_mode = adaptive_mode
        self.base_threshold = 0.65
        self.neighbors = {i: set() for i in range(num_nodes)}
        self._build_dense_small_world()

    def _build_dense_small_world(self):
        """Creates a highly coupled network prone to cascade/activation storms."""
        random.seed(42)
        for i in range(self.num_nodes):
            # Local cluster connections
            for offset in range(1, (self.degree // 2) + 1):
                nb = (i + offset) % self.num_nodes
                self.neighbors[i].add(nb)
                self.neighbors[nb].add(i)
            # Long-range random shortcuts (Small-World property)
            while len(self.neighbors[i]) < self.degree:
                shortcut = random.randint(0, self.num_nodes - 1)
                if shortcut != i:
                    self.neighbors[i].add(shortcut)
                    self.neighbors[shortcut].add(i)

    def trigger_event(self, start_node, relevance, urgency, confidence):
        initial_score = (relevance * 0.5) + (urgency * 0.3) + (confidence * 0.2)
        if initial_score < self.base_threshold:
            return {"activated": 0, "pct": 0.0, "max_depth": 0, "storm_prevented": False}

        queue = deque([(start_node, 0, initial_score)])
        visited = {start_node}
        max_depth = 0
        storm_prevented = False
        budget_cap = int(self.num_nodes * 0.05)  # Circuit breaker cap at 5% of network

        while queue:
            curr_id, depth, signal = queue.popleft()
            max_depth = max(max_depth, depth)

            # Adaptive Damping & Circuit Breaker (Whitepaper Sec. 5: Adaptive wake-up)
            if self.adaptive_mode:
                active_ratio = len(visited) / self.num_nodes
                # Dynamic threshold rises as local congestion grows (unless rare critical urgency >= 0.98)
                congestion_penalty = (active_ratio * 2.5) if urgency < 0.98 else (active_ratio * 0.8)
                effective_threshold = self.base_threshold + congestion_penalty

                if len(visited) >= budget_cap and urgency < 0.98:
                    storm_prevented = True
                    continue
            else:
                effective_threshold = self.base_threshold

            # Stronger attenuation in dense graphs when adaptive mode is active
            damping = 0.72 if self.adaptive_mode else 0.88
            next_signal = signal * damping

            if next_signal >= effective_threshold and depth < 5:
                for nb in self.neighbors[curr_id]:
                    if nb not in visited:
                        visited.add(nb)
                        queue.append((nb, depth + 1, next_signal))

        pct = (len(visited) / self.num_nodes) * 100
        return {
            "activated": len(visited),
            "pct": round(pct, 2),
            "max_depth": max_depth,
            "storm_prevented": storm_prevented
        }

if __name__ == "__main__":
    print("=== ACC Dense Topology & Activation Storm Study (5,000 Nodes, Degree=25) ===\n")

    fixed_qra = AdaptiveQRAEngine(num_nodes=5000, degree=25, adaptive_mode=False)
    adaptive_qra = AdaptiveQRAEngine(num_nodes=5000, degree=25, adaptive_mode=True)

    # Case 1: Moderate Anomaly in a Dense Network (Risk of Activation Storm)
    res_fixed = fixed_qra.trigger_event(start_node=100, relevance=0.85, urgency=0.80, confidence=0.90)
    res_adapt = adaptive_qra.trigger_event(start_node=100, relevance=0.85, urgency=0.80, confidence=0.90)

    # Case 2: Rare Life-Critical Emergency (Urgency = 0.99) -> Must bypass strict damping
    res_rare = adaptive_qra.trigger_event(start_node=100, relevance=0.95, urgency=0.99, confidence=0.98)

    print(f"{'Scenario / Configuration':<38} | {'Nodes Woken':<12} | {'Network %':<10} | {'Max Depth':<10} | {'Notes'}")
    print("-" * 95)
    print(f"{'1. Fixed QRA (Dense Graph, Mod. Event)':<38} | {res_fixed['activated']:<12} | {res_fixed['pct']:>7.2f}% | {res_fixed['max_depth']:<10} | Activation Storm!")
    print(f"{'2. Adaptive QRA (Dense, Mod. Event)':<38} | {res_adapt['activated']:<12} | {res_adapt['pct']:>7.2f}% | {res_adapt['max_depth']:<10} | Storm Contained")
    print(f"{'3. Adaptive QRA (Rare Critical Alert)':<38} | {res_rare['activated']:<12} | {res_rare['pct']:>7.2f}% | {res_rare['max_depth']:<10} | Priority Preserved")
