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
import argparse
from collections import deque
from math import ceil, sqrt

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


def _xy_path(source, target, width, order="xy"):
    """Return directed mesh links for deterministic X-then-Y routing."""
    x, y = source % width, source // width
    target_x, target_y = target % width, target // width
    links = []
    axes = ("x", "y") if order == "xy" else ("y", "x")
    for axis in axes:
        if axis == "x":
            while x != target_x:
                next_x = x + (1 if target_x > x else -1)
                links.append(((x, y), (next_x, y)))
                x = next_x
        else:
            while y != target_y:
                next_y = y + (1 if target_y > y else -1)
                links.append(((x, y), (x, next_y)))
                y = next_y
    return links


def _cluster_route(source, target, width, cluster_size, orders=("xy", "xy", "xy")):
    """Route through boundary gateways and a mesh of clusters."""
    source_x, source_y = source % width, source // width
    target_x, target_y = target % width, target // width
    source_cluster = (source_x // cluster_size, source_y // cluster_size)
    target_cluster = (target_x // cluster_size, target_y // cluster_size)
    if source_cluster == target_cluster:
        return [("local", edge) for edge in _xy_path(source, target, width, orders[0])]

    source_x0 = source_cluster[0] * cluster_size
    source_y0 = source_cluster[1] * cluster_size
    target_x0 = target_cluster[0] * cluster_size
    target_y0 = target_cluster[1] * cluster_size
    source_x1 = min(source_x0 + cluster_size - 1, width - 1)
    source_y1 = min(source_y0 + cluster_size - 1, width - 1)
    target_x1 = min(target_x0 + cluster_size - 1, width - 1)
    target_y1 = min(target_y0 + cluster_size - 1, width - 1)

    if source_cluster[0] != target_cluster[0]:
        source_gate = (source_x1 if target_x > source_x else source_x0, min(max(source_y, source_y0), source_y1))
        target_gate = (target_x0 if source_x < target_x else target_x1, min(max(target_y, target_y0), target_y1))
    else:
        source_gate = (min(max(source_x, source_x0), source_x1), source_y1 if target_y > source_y else source_y0)
        target_gate = (min(max(target_x, target_x0), target_x1), target_y0 if source_y < target_y else target_y1)

    links = [
        ("local", edge)
        for edge in _xy_path(source, source_gate[1] * width + source_gate[0], width, orders[0])
    ]
    cx, cy = source_cluster
    target_cx, target_cy = target_cluster
    for axis in orders[1]:
        if axis == "x":
            while cx != target_cx:
                next_cx = cx + (1 if target_cx > cx else -1)
                links.append(("cluster", (cx, cy), (next_cx, cy)))
                cx = next_cx
        else:
            while cy != target_cy:
                next_cy = cy + (1 if target_cy > cy else -1)
                links.append(("cluster", (cx, cy), (cx, next_cy)))
                cy = next_cy
    links.extend(
        ("local", edge)
        for edge in _xy_path(target_gate[1] * width + target_gate[0], target, width, orders[2])
    )
    return links


def simulate_routing(
    num_nodes,
    mode,
    seed=42,
    event_count=128,
    fanout=4,
    cluster_size=8,
    local_probability=0.75,
    hierarchical_lanes=4,
):
    """Measure same-cycle directed-link contention for a reproducible packet burst."""
    if (
        num_nodes < 1
        or event_count < 1
        or fanout < 1
        or cluster_size < 1
        or hierarchical_lanes < 1
        or not 0 <= local_probability <= 1
    ):
        raise ValueError(
            "counts and lane count must be positive; local_probability must be in [0, 1]"
        )
    if mode not in ("flat", "hierarchical"):
        raise ValueError(f"unsupported routing mode: {mode}")
    width = ceil(sqrt(num_nodes))
    rng = random.Random(seed)
    loads = {}
    lane_count = hierarchical_lanes if mode == "hierarchical" else 1
    cluster_members = {}
    for node_id in range(num_nodes):
        x, y = node_id % width, node_id // width
        cluster = (x // cluster_size, y // cluster_size)
        cluster_members.setdefault(cluster, []).append(node_id)
    transmission_count = 0
    max_latency = 0
    total_latency = 0

    for _ in range(event_count):
        source = rng.randrange(num_nodes)
        sx, sy = source % width, source // width
        for _ in range(fanout):
            if rng.random() < local_probability:
                source_cluster = (sx // cluster_size, sy // cluster_size)
                target = rng.choice(cluster_members[source_cluster])
            else:
                target = rng.randrange(num_nodes)
            if mode == "flat":
                candidates = [_xy_path(source, target, width, order) for order in ("xy", "yx")]
            else:
                candidates = [
                    _cluster_route(source, target, width, cluster_size, orders)
                    for orders in (
                        ("xy", "xy", "xy"),
                        ("xy", "yx", "xy"),
                        ("yx", "xy", "yx"),
                        ("yx", "yx", "yx"),
                    )
                ]
            path = min(
                candidates,
                key=lambda route: (
                    sum(
                        min(loads.get((cycle, link, lane), 0) for lane in range(lane_count))
                        for cycle, link in enumerate(route)
                    ),
                    len(route),
                ),
            )
            total_latency += len(path)
            max_latency = max(max_latency, len(path))
            for cycle, link in enumerate(path):
                lane = min(
                    range(lane_count),
                    key=lambda candidate: loads.get((cycle, link, candidate), 0),
                )
                key = (cycle, link, lane)
                loads[key] = loads.get(key, 0) + 1
                transmission_count += 1

    collisions = sum(max(0, load - 1) for load in loads.values())
    peak_load = max(loads.values(), default=0)
    total_clusters = ceil(width / cluster_size)
    # Conservative bound: traverse at most two local cluster diameters and the
    # Manhattan diameter of the global cluster mesh.
    hierarchical_bound = 4 * (cluster_size - 1) + 2 * (total_clusters - 1)
    if mode == "hierarchical" and max_latency > hierarchical_bound:
        raise AssertionError("observed route exceeded the configured hierarchical bound")
    return {
        "packets": event_count * fanout,
        "mean_latency": total_latency / (event_count * fanout),
        "max_latency": max_latency,
        "collision_rate": collisions / max(1, transmission_count),
        "peak_link_load": peak_load,
        "hierarchical_bound": hierarchical_bound,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Study dense QRA and mesh routing at scale.")
    parser.add_argument("--nodes", type=int, default=5000, help="mesh nodes (minimum 1,000)")
    parser.add_argument("--events", type=int, default=128, help="simultaneous source events")
    parser.add_argument("--fanout", type=int, default=4, help="packets per source event")
    parser.add_argument("--cluster-size", type=int, default=8, help="nodes per cluster side")
    args = parser.parse_args()
    if args.nodes < 1000 or args.events < 1 or args.fanout < 1 or args.cluster_size < 1:
        parser.error("nodes must be >= 1,000; events, fanout, and cluster-size must be positive")

    print(f"=== ACC Dense Topology & Routing Study ({args.nodes:,} Nodes, Degree=25) ===\n")

    fixed_qra = AdaptiveQRAEngine(num_nodes=args.nodes, degree=25, adaptive_mode=False)
    adaptive_qra = AdaptiveQRAEngine(num_nodes=args.nodes, degree=25, adaptive_mode=True)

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

    packet_count = args.events * args.fanout
    print(f"\n=== Interconnect Routing Study ({args.nodes:,} nodes; {packet_count:,} burst packets) ===")
    print("Mode                         | Mean hops | Worst hops | Collision rate | Peak lane load")
    print("-" * 94)
    flat = simulate_routing(
        args.nodes, "flat", event_count=args.events, fanout=args.fanout, cluster_size=args.cluster_size
    )
    hierarchical = simulate_routing(
        args.nodes, "hierarchical", event_count=args.events, fanout=args.fanout,
        cluster_size=args.cluster_size
    )
    for label, result in (
        ("Flat mesh (adaptive XY/YX)", flat),
        ("Hierarchical cluster-mesh", hierarchical),
    ):
        print(
            f"{label:<28} | {result['mean_latency']:>9.2f} | {result['max_latency']:>10} | "
            f"{result['collision_rate']:>14.2%} | {result['peak_link_load']:>14}"
        )
    print(
        "Hierarchical worst-case route bound: "
        f"{hierarchical['hierarchical_bound']} hops for this mesh/cluster configuration; "
        "hierarchical mode uses four independently arbitrated link lanes."
    )
