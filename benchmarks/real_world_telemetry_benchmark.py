# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Synthetic industrial telemetry benchmark; every method receives the same samples."""

import math
import random
from dataclasses import dataclass


DEFAULT_STEPS = 5_000
POLL_INTERVAL = 1


def generate_telemetry(steps=DEFAULT_STEPS, seed=42):
    """Generate four-channel turbofan telemetry with known degradation labels."""
    rng = random.Random(seed)
    samples = []
    for step in range(steps):
        degradation = max(0.0, min(1.0, (step - 1_800) / max(1, steps - 1_800)))
        transient = 0.0
        if 700 <= step % 1_400 < 900:
            transient = (step % 1_400 - 700) / 200.0
        elif 900 <= step % 1_400 < 1_100:
            transient = (1_100 - step % 1_400) / 200.0

        values = {
            "temperature": 72.0 + 8.0 * transient + 22.0 * degradation + rng.gauss(0, 1.0),
            "vibration": 0.32 + 0.12 * transient + 1.55 * degradation + rng.gauss(0, 0.055),
            "rpm": 1_800.0 + 110.0 * transient - 75.0 * degradation + rng.gauss(0, 8.0),
            "pressure": 8.2 + 0.45 * transient - 1.35 * degradation + rng.gauss(0, 0.08),
        }

        # Isolated spikes and dropouts model sensor faults, not bearing damage.
        if step in (431, 1_327, 2_744, 4_281):
            values["vibration"] += rng.choice((1.3, -1.3))
        if step in (913, 3_509):
            values["temperature"] += 35.0
        if step in (1_044, 3_888):
            values["pressure"] = None

        samples.append({
            "step": step,
            "values": values,
            "fault": degradation >= 0.56,
            "degradation": degradation,
        })
    return samples


def _raw_alarm(values):
    return (
        (values["vibration"] is not None and values["vibration"] >= 1.12)
        or (values["temperature"] is not None and values["temperature"] >= 96.0)
        or (values["pressure"] is not None and values["pressure"] <= 6.72)
    )


def _metrics(predictions, labels):
    true_positive = sum(p and y for p, y in zip(predictions, labels))
    false_positive = sum(p and not y for p, y in zip(predictions, labels))
    false_negative = sum(not p and y for p, y in zip(predictions, labels))
    healthy_count = sum(not label for label in labels)
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    false_positive_rate = false_positive / healthy_count if healthy_count else 0.0
    return {
        "precision_pct": 100.0 * precision,
        "recall_pct": 100.0 * recall,
        "false_positive_alert_rate_pct": 100.0 * false_positive_rate,
    }


def _acc_predictions(samples):
    predictions = []
    previous = {key: None for key in ("temperature", "vibration", "rpm", "pressure")}
    vibration_streak = 0
    ops = 0

    for sample in samples:
        values = sample["values"]
        usable = {}
        conflict = False
        for sensor, value in values.items():
            ops += 1  # sensor ingest includes value validation
            old = previous[sensor]
            if value is not None and old is not None:
                jump_limit = {"temperature": 20.0, "vibration": 0.85, "rpm": 350.0, "pressure": 1.8}[sensor]
                if abs(value - old) > jump_limit:
                    conflict = True
                    ops += 1  # dual-time conflict quarantine
            if value is not None and not (conflict and old is not None and abs(value - old) > jump_limit):
                usable[sensor] = value
            if value is not None:
                previous[sensor] = value

        vib = usable.get("vibration")
        temp = usable.get("temperature")
        pressure = usable.get("pressure")
        vib_abnormal = vib is not None and vib >= 1.12
        vibration_streak = vibration_streak + 1 if vib_abnormal else 0
        corroborating_channels = int(temp is not None and temp >= 96.0) + int(
            pressure is not None and pressure <= 6.72
        )
        urgency = max(
            (vib - 0.32) / 1.55 if vib is not None else 0.0,
            (temp - 72.0) / 35.0 if temp is not None else 0.0,
            (8.2 - pressure) / 1.5 if pressure is not None else 0.0,
        )
        adaptive_threshold = 0.45 + (0.08 if urgency < 0.35 else 0.0)
        candidate = (
            (vib_abnormal and vibration_streak >= 3 and urgency >= adaptive_threshold)
            or (corroborating_channels >= 2 and urgency >= adaptive_threshold)
        )
        ops += 2  # QRA threshold/decision; CP runs only for candidate alerts
        if candidate:
            ops += 1
        predictions.append(bool(candidate and not conflict))
    return predictions, ops


def _polling_predictions(samples):
    predictions = []
    last_alarm = False
    ops = 0
    for sample in samples:
        if sample["step"] % POLL_INTERVAL == 0:
            values = sample["values"]
            ops += 9  # four reads, threshold checks, and one aggregate decision
            last_alarm = _raw_alarm(values)
        predictions.append(last_alarm)
    return predictions, ops


def _event_queue_predictions(samples):
    predictions = []
    last_values = {key: None for key in ("temperature", "vibration", "rpm", "pressure")}
    alarm = False
    ops = 0
    for sample in samples:
        values = sample["values"]
        changed = False
        for sensor, value in values.items():
            old = last_values[sensor]
            ops += 1
            if value is not None and (old is None or abs(value - old) >= 0.025):
                changed = True
                ops += 2  # enqueue and dequeue for each changed channel
            if value is not None:
                last_values[sensor] = value
        if changed:
            ops += 4  # classification and queue-side event handling
            alarm = _raw_alarm(values)
        predictions.append(alarm)
    return predictions, ops


def run_benchmark(steps=DEFAULT_STEPS, seed=42):
    samples = generate_telemetry(steps=steps, seed=seed)
    labels = [sample["fault"] for sample in samples]
    methods = {
        "ACC (DCR + QRA + CP)": _acc_predictions,
        "Periodic Polling": _polling_predictions,
        "Std EDQ": _event_queue_predictions,
    }
    results = {}
    for name, evaluator in methods.items():
        predictions, operations = evaluator(samples)
        results[name] = {
            "total_logical_operations": operations,
            **_metrics(predictions, labels),
        }
    acc_operations = results["ACC (DCR + QRA + CP)"]["total_logical_operations"]
    for baseline in ("Periodic Polling", "Std EDQ"):
        baseline_operations = results[baseline]["total_logical_operations"]
        results["ACC (DCR + QRA + CP)"][f"operation_reduction_vs_{baseline.lower().replace(' ', '_')}"] = (
            100.0 * (baseline_operations - acc_operations) / baseline_operations
            if baseline_operations else 0.0
        )
    return results


def print_report(results=None):
    results = results or run_benchmark()
    header = (
        f"{'Method':<24} {'Logical Ops':>13} {'Recall %':>10} "
        f"{'Precision %':>12} {'False Positive %':>18} "
        f"{'Reduction vs Polling':>22} {'Reduction vs EDQ':>18}"
    )
    print("=== SYNTHETIC Industrial Turbofan / Bearing Fault Detection (5,000 time steps) ===")
    print("All methods receive the same generated sensor values and fault labels.")
    print(header)
    print("-" * len(header))
    for name, row in results.items():
        reduction_polling = row.get("operation_reduction_vs_periodic_polling", 0.0)
        reduction_edq = row.get("operation_reduction_vs_std_edq", 0.0)
        print(
            f"{name:<24} {row['total_logical_operations']:>13} "
            f"{row['recall_pct']:>9.2f}% {row['precision_pct']:>11.2f}% "
            f"{row['false_positive_alert_rate_pct']:>17.2f}% "
            f"{reduction_polling:>21.2f}% {reduction_edq:>17.2f}%"
        )
    print(
        "Logical-operation accounting only: Std EDQ can cost more than polling "
        "because each changed channel incurs change detection plus queue "
        "enqueue/dequeue and event classification; polling counts a fixed "
        "aggregate read/check/decision per sample. These operation weights are "
        "model assumptions, not measured hardware costs."
    )


if __name__ == "__main__":
    print_report()
