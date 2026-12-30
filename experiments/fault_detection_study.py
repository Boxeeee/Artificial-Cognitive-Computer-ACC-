# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""
Fault detection study: local threshold, direct-neighbor voting, and ACC propagation.

The synthetic graph has:
- healthy nodes with noisy readings
- isolated severe faults
- regional correlated faults whose individual readings stay below the local threshold
- healthy regions with random coincident-looking spikes

Ground-truth labels are used only for precision/recall/F1 scoring.
"""

import random
import statistics

SEED_COUNT = 30
TUNING_SEED_COUNT = 10


def build_graph(width=10, height=10):
    nodes = [(x, y) for y in range(height) for x in range(width)]
    neighbors = {}
    for x, y in nodes:
        direct = []
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            other = (x + dx, y + dy)
            if other in nodes:
                direct.append(other)
        neighbors[(x, y)] = direct
    return nodes, neighbors


def generate_data(seed, nodes, neighbors):
    rng = random.Random(seed)
    readings = {node: rng.gauss(40.0, 2.0) for node in nodes}
    labels = {node: False for node in nodes}

    # Isolated severe faults.
    isolated = rng.sample(nodes, 5)
    for node in isolated:
        readings[node] = rng.uniform(72.0, 85.0)
        labels[node] = True

    # A regional fault cluster: every node is below the 65 C severe threshold.
    region_x = rng.randint(1, 8)
    region_y = rng.randint(1, 8)
    region = [(region_x, region_y), (region_x + 1, region_y),
              (region_x, region_y + 1), (region_x + 1, region_y + 1)]
    for node in region:
        readings[node] = rng.uniform(56.0, 64.0)
        labels[node] = True

    # Healthy one-off spikes create false-alarm opportunities.
    healthy_spike_pool = [node for node in nodes if node not in region and node not in isolated]
    for node in rng.sample(healthy_spike_pool, 6):
        readings[node] = rng.uniform(68.0, 78.0)

    return readings, labels


def metrics(predictions, labels):
    tp = sum(predictions[n] and labels[n] for n in labels)
    fp = sum(predictions[n] and not labels[n] for n in labels)
    fn = sum(not predictions[n] and labels[n] for n in labels)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1, fp


def local_threshold(readings, nodes, neighbors, threshold):
    del neighbors
    operations = len(nodes)
    predictions = {node: readings[node] >= threshold for node in nodes}
    return predictions, operations


def neighbor_rule(readings, nodes, neighbors, mild_threshold, k):
    predictions = {}
    operations = 0
    for node in nodes:
        operations += 1
        mild = readings[node] >= mild_threshold
        if mild:
            abnormal_neighbors = sum(readings[nb] >= mild_threshold for nb in neighbors[node])
            operations += len(neighbors[node])
            predictions[node] = abnormal_neighbors >= k
        else:
            predictions[node] = False
    return predictions, operations


def acc_propagation(readings, nodes, neighbors, mild_threshold, acc_threshold, decay, depth):
    evidence = {node: 0.0 for node in nodes}
    operations = 0

    for node in nodes:
        operations += 1
        if readings[node] >= mild_threshold:
            initial = min(1.0, max(0.0, (readings[node] - 50.0) / 35.0))
            queue = [(node, initial, 0)]
            visited = set()
            while queue:
                current, signal, current_depth = queue.pop(0)
                if (current, current_depth) in visited:
                    continue
                visited.add((current, current_depth))
                evidence[current] = max(evidence[current], signal)
                operations += 1
                if current_depth < depth:
                    for nb in neighbors[current]:
                        operations += 1
                        next_signal = signal * decay
                        if next_signal >= acc_threshold * 0.25:
                            queue.append((nb, next_signal, current_depth + 1))

    predictions = {node: evidence[node] >= acc_threshold for node in nodes}
    operations += len(nodes)
    return predictions, operations


def tune_methods(nodes, neighbors, tuning_seeds):
    local_best = None
    neighbor_best = None
    acc_best = None

    local_params = [60.0, 62.0, 65.0, 68.0, 70.0]
    neighbor_params = [
        (mild, k)
        for mild in (50.0, 52.0, 55.0, 58.0, 60.0)
        for k in (1, 2, 3)
    ]
    acc_params = [
        (mild, threshold, decay, depth)
        for mild in (50.0, 52.0, 55.0, 58.0, 60.0)
        for threshold in (0.35, 0.45, 0.55, 0.65, 0.75)
        for decay in (0.50, 0.65, 0.80)
        for depth in (1, 2)
    ]

    tuning_data = [generate_data(seed, nodes, neighbors) for seed in tuning_seeds]

    for threshold in local_params:
        scores = []
        for readings, labels in tuning_data:
            predictions, _ = local_threshold(readings, nodes, neighbors, threshold)
            scores.append(metrics(predictions, labels)[2])
        mean_f1 = statistics.mean(scores)
        if local_best is None or mean_f1 > local_best[0]:
            local_best = (mean_f1, threshold)

    for mild, k in neighbor_params:
        scores = []
        for readings, labels in tuning_data:
            predictions, _ = neighbor_rule(readings, nodes, neighbors, mild, k)
            scores.append(metrics(predictions, labels)[2])
        mean_f1 = statistics.mean(scores)
        if neighbor_best is None or mean_f1 > neighbor_best[0]:
            neighbor_best = (mean_f1, mild, k)

    for mild, threshold, decay, depth in acc_params:
        scores = []
        for readings, labels in tuning_data:
            predictions, _ = acc_propagation(
                readings, nodes, neighbors, mild, threshold, decay, depth
            )
            scores.append(metrics(predictions, labels)[2])
        mean_f1 = statistics.mean(scores)
        if acc_best is None or mean_f1 > acc_best[0]:
            acc_best = (mean_f1, mild, threshold, decay, depth)

    return local_best, neighbor_best, acc_best


def summarize(rows):
    precision = statistics.mean(row[0] for row in rows)
    recall = statistics.mean(row[1] for row in rows)
    f1 = statistics.mean(row[2] for row in rows)
    false_alarms = statistics.mean(row[3] for row in rows)
    return precision, recall, f1, false_alarms


def print_report():
    nodes, neighbors = build_graph()
    tuning_seeds = list(range(1000, 1000 + TUNING_SEED_COUNT))
    test_seeds = list(range(2000, 2000 + SEED_COUNT))
    local_best, neighbor_best, acc_best = tune_methods(nodes, neighbors, tuning_seeds)

    local_threshold_value = local_best[1]
    neighbor_mild, neighbor_k = neighbor_best[1], neighbor_best[2]
    acc_mild, acc_threshold, acc_decay, acc_depth = acc_best[1:]

    rows = {"Local threshold": [], "Neighbor rule": [], "ACC propagation": []}
    operations = {"Local threshold": [], "Neighbor rule": [], "ACC propagation": []}

    for seed in test_seeds:
        readings, labels = generate_data(seed, nodes, neighbors)

        predictions, op_count = local_threshold(
            readings, nodes, neighbors, local_threshold_value
        )
        rows["Local threshold"].append(metrics(predictions, labels))
        operations["Local threshold"].append(op_count)

        predictions, op_count = neighbor_rule(
            readings, nodes, neighbors, neighbor_mild, neighbor_k
        )
        rows["Neighbor rule"].append(metrics(predictions, labels))
        operations["Neighbor rule"].append(op_count)

        predictions, op_count = acc_propagation(
            readings, nodes, neighbors, acc_mild, acc_threshold, acc_decay, acc_depth
        )
        rows["ACC propagation"].append(metrics(predictions, labels))
        operations["ACC propagation"].append(op_count)

    print("=== Fault Detection Study ===")
    print("Synthetic 10x10 graph; 30 test seeds; 10 separate tuning seeds")
    print("Tuned parameters:")
    print("  local threshold: %.1f C" % local_threshold_value)
    print("  neighbor rule: mild >= %.1f C, k >= %d" % (neighbor_mild, neighbor_k))
    print(
        "  ACC: mild >= %.1f C, score >= %.2f, decay %.2f, depth %d"
        % (acc_mild, acc_threshold, acc_decay, acc_depth)
    )
    print()
    print(
        "{:<18} {:>9} {:>8} {:>8} {:>14} {:>16}".format(
            "Method", "Precision", "Recall", "F1", "False alarms",
            "Ops mean +/- std"
        )
    )
    print("-" * 78)
    for method in ("Local threshold", "Neighbor rule", "ACC propagation"):
        summary = summarize(rows[method])
        op_mean = statistics.mean(operations[method])
        op_std = statistics.pstdev(operations[method])
        print(
            "{:<18} {:>9.3f} {:>8.3f} {:>8.3f} {:>14.2f} {:>9.1f} +/- {:<5.1f}".format(
                method, summary[0], summary[1], summary[2], summary[3],
                op_mean, op_std
            )
        )

    neighbor_f1 = summarize(rows["Neighbor rule"])[2]
    acc_f1 = summarize(rows["ACC propagation"])[2]
    if acc_f1 > neighbor_f1:
        print("\nACC achieved better F1 than the direct-neighbor rule.")
    else:
        print("\nACC was not better than the direct-neighbor rule; no result was biased into ACC's favor.")


if __name__ == "__main__":
    print_report()
