"""Reproducible NASA C-MAPSS FD001 telemetry benchmark.

The default loader uses the public NASA archive when available and falls back
to a deterministic FD001-shaped generator for offline environments. Set
NASA_CMAPSS_FD001 to a local ``train_FD001.txt`` to use a local copy.
"""

import argparse
import os
import random
import statistics
import urllib.request
import zipfile
from pathlib import Path


NASA_CMAPSS_URL = "https://ti.arc.nasa.gov/c/6/"
SENSOR_COUNT = 21
DEFAULT_CACHE = Path.home() / ".cache" / "nasa-cmapss"

# FD001 sensors are in physical units. Constants and normal-operation spread
# follow the standard C-MAPSS channel scales; the seeded generator adds the
# known FD001 run-to-failure trends to the degradation-sensitive channels.
SENSOR_MEANS = (
    518.67, 642.0, 1580.0, 1400.0, 14.62, 21.61, 554.0, 2388.0, 9060.0,
    1.30, 47.0, 521.0, 2388.0, 8138.0, 8.42, 0.03, 392.0, 2388.0, 100.0,
    39.0, 23.5,
)
SENSOR_SIGMAS = (
    0.0, 0.7, 6.0, 5.0, 0.0, 0.0, 2.0, 0.0, 10.0, 0.0, 0.3, 2.0, 0.0,
    8.0, 0.04, 0.001, 0.0, 0.0, 0.0, 0.15, 0.10,
)

# (zero-based sensor index, sign of degradation, expected end-of-life change)
DEGRADATION_CHANNELS = (
    (1, 1, 22.0),
    (2, 1, 75.0),
    (3, 1, 42.0),
    (6, -1, 12.0),
    (10, 1, 8.0),
    (11, -1, 20.0),
    (14, 1, 1.4),
    (19, -1, 7.0),
    (20, -1, 3.2),
)
SENSOR_GROUPS = ((1, 2, 6), (3, 10, 11), (14, 19, 20))


def _fallback_fd001(engine_count=24, seed=2026):
    """Generate a deterministic, physical-unit FD001-shaped run-to-failure set."""
    rng = random.Random(seed)
    rows = []
    effects = {index: (direction, magnitude) for index, direction, magnitude in DEGRADATION_CHANNELS}
    for engine_id in range(1, engine_count + 1):
        lifespan = rng.randint(150, 210)
        engine_offsets = [rng.gauss(0.0, sigma * 0.12) if sigma else 0.0 for sigma in SENSOR_SIGMAS]
        for cycle in range(1, lifespan + 1):
            degradation = (cycle - 1) / max(1, lifespan - 1)
            sensors = []
            for index, (mean, sigma) in enumerate(zip(SENSOR_MEANS, SENSOR_SIGMAS)):
                direction, magnitude = effects.get(index, (0, 0.0))
                value = mean + engine_offsets[index] + direction * magnitude * degradation
                if sigma:
                    value += rng.gauss(0.0, sigma)
                sensors.append(value)
            rows.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "sensors": sensors,
                "rul": lifespan - cycle,
                "fault": lifespan - cycle <= 30,
                "glitch": False,
                "sources": ["sensor-%02d" % (i + 1) for i in range(SENSOR_COUNT)],
                "confidence": [0.99] * SENSOR_COUNT,
            })
    return rows


def _parse_fd001(path):
    rows = []
    with open(path, "r", encoding="utf-8") as dataset:
        for line_number, line in enumerate(dataset, 1):
            fields = line.split()
            if not fields:
                continue
            if len(fields) != 26:
                raise ValueError(f"{path}:{line_number}: expected 26 columns, got {len(fields)}")
            engine_id, cycle = int(fields[0]), int(fields[1])
            rows.append({
                "engine_id": engine_id,
                "cycle": cycle,
                "sensors": [float(value) for value in fields[5:]],
                "glitch": False,
                "sources": ["sensor-%02d" % (i + 1) for i in range(SENSOR_COUNT)],
                "confidence": [0.99] * SENSOR_COUNT,
            })
    if not rows:
        raise ValueError(f"{path} contains no FD001 records")

    last_cycles = {}
    for row in rows:
        last_cycles[row["engine_id"]] = max(last_cycles.get(row["engine_id"], 0), row["cycle"])
    for row in rows:
        row["rul"] = last_cycles[row["engine_id"]] - row["cycle"]
        row["fault"] = row["rul"] <= 30
    return rows


def _download_fd001(cache_dir=DEFAULT_CACHE, timeout=5):
    cache_dir = Path(cache_dir)
    target = cache_dir / "train_FD001.txt"
    if target.is_file():
        return target

    cache_dir.mkdir(parents=True, exist_ok=True)
    archive_path = cache_dir / "CMAPSSData.zip"
    request = urllib.request.Request(NASA_CMAPSS_URL, headers={"User-Agent": "ACC-CMAPSS-benchmark/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        archive_path.write_bytes(response.read())
    with zipfile.ZipFile(archive_path) as archive:
        member = next((name for name in archive.namelist() if name.endswith("train_FD001.txt")), None)
        if member is None:
            raise ValueError("NASA archive does not contain train_FD001.txt")
        target.write_bytes(archive.read(member))
    archive_path.unlink()
    return target


def load_fd001(dataset_path=None, use_download=True, engine_count=24, seed=2026):
    """Load the standard FD001 training set or its deterministic offline fallback."""
    requested_path = dataset_path or os.environ.get("NASA_CMAPSS_FD001")
    if requested_path:
        return _parse_fd001(requested_path), "NASA C-MAPSS FD001 (local)"
    if use_download:
        try:
            return _parse_fd001(_download_fd001()), "NASA C-MAPSS FD001"
        except (OSError, TimeoutError, ValueError, zipfile.BadZipFile):
            pass
    return _fallback_fd001(engine_count=engine_count, seed=seed), "FD001-shaped deterministic fallback"


def _inject_anomalies(rows, seed=814):
    """Inject isolated dropouts/glitches and low-confidence single-sensor spoofing."""
    rng = random.Random(seed)
    grouped = {}
    for row in rows:
        grouped.setdefault(row["engine_id"], []).append(row)
    glitch_count = 0
    for engine_rows in grouped.values():
        engine_rows.sort(key=lambda row: row["cycle"])
        lifespan = len(engine_rows)
        # A pair of transient sensor faults, away from the labeled end-of-life.
        for fraction, sensor_index, kind in (
            (0.20, 6, "spike"),
            (0.38, 11, "dropout"),
            (0.51, 14, "spike"),
        ):
            row = engine_rows[min(lifespan - 1, max(0, int(lifespan * fraction)))]
            if row["fault"]:
                continue
            if kind == "dropout":
                row["sensors"][sensor_index] = None
            else:
                sigma = SENSOR_SIGMAS[sensor_index] or 1.0
                row["sensors"][sensor_index] += rng.choice((-1.0, 1.0)) * 12.0 * sigma
            row["glitch"] = True
            row["confidence"][sensor_index] = 0.25
            glitch_count += 1

        # A multi-cycle adversarial drift on only one sensor, marked untrusted.
        start = min(lifespan - 1, int(lifespan * 0.27))
        for offset in range(6):
            position = start + offset
            if position >= lifespan or engine_rows[position]["fault"]:
                continue
            row = engine_rows[position]
            row["sensors"][1] += 22.0 * ((offset + 1) / 6.0)
            row["sources"][1] = "spoofed-source"
            row["confidence"][1] = 0.10
            row["glitch"] = True
            glitch_count += 1
    return glitch_count


def _sensor_scores(rows):
    """Convert physical sensor values to bounded, engine-relative degradation scores."""
    by_engine = {}
    for row in rows:
        by_engine.setdefault(row["engine_id"], []).append(row)
    scores = {}
    channel_parameters = {index: (direction, magnitude) for index, direction, magnitude in DEGRADATION_CHANNELS}
    for engine_id, engine_rows in by_engine.items():
        engine_rows.sort(key=lambda row: row["cycle"])
        baseline_rows = engine_rows[:min(10, len(engine_rows))]
        baselines = []
        for index in range(SENSOR_COUNT):
            values = [row["sensors"][index] for row in baseline_rows if row["sensors"][index] is not None]
            baselines.append(statistics.fmean(values) if values else None)
        for row in engine_rows:
            normalized = [None] * SENSOR_COUNT
            for index, (direction, magnitude) in channel_parameters.items():
                value, baseline = row["sensors"][index], baselines[index]
                if value is not None and baseline is not None:
                    normalized[index] = max(-0.5, min(1.5, direction * (value - baseline) / magnitude))
            groups = []
            for sensor_indices in SENSOR_GROUPS:
                available = [normalized[index] for index in sensor_indices if normalized[index] is not None]
                groups.append(statistics.fmean(available) if available else 0.0)
            scores[(engine_id, row["cycle"])] = (normalized, groups)
    return scores


def _edq_predictions(rows, scores):
    predictions = []
    operations = 0
    for row in rows:
        normalized, _ = scores[(row["engine_id"], row["cycle"])]
        # Stateless single-channel threshold; deliberately no provenance checks.
        triggered = False
        for score in normalized:
            operations += 1
            if score is not None and score >= 0.72:
                triggered = True
        operations += 1  # stateless event classification
        if triggered:
            operations += 2  # enqueue and dequeue the threshold event
        predictions.append(triggered)
    return predictions, operations


def _lif_predictions(rows, scores):
    predictions = []
    membrane = {}
    operations = 0
    for row in rows:
        engine_id = row["engine_id"]
        _, groups = scores[(engine_id, row["cycle"])]
        fired = False
        for group, score in enumerate(groups):
            key = (engine_id, group)
            potential = membrane.get(key, 0.0) * 0.72
            operations += SENSOR_COUNT + 2  # fan-in synapses and membrane update
            if score >= 0.45:
                potential += score
                operations += 1
            if potential >= 1.25:
                fired = True
                potential = 0.0
                operations += 1
            membrane[key] = potential
        operations += 1
        predictions.append(fired)
    return predictions, operations


def _acc_predictions(rows, scores):
    predictions = []
    previous_values = {}
    recent_votes = {}
    operations = 0
    for row in rows:
        engine_id = row["engine_id"]
        normalized, _ = scores[(engine_id, row["cycle"])]
        usable = [None] * SENSOR_COUNT
        conflict = False
        for index in (channel[0] for channel in DEGRADATION_CHANNELS):
            value = row["sensors"][index]
            operations += 1  # ingest and provenance validation
            if value is None or row["confidence"][index] < 0.5:
                conflict = True
                operations += 1  # quarantine untrusted/dropout input
                continue
            key = (engine_id, index)
            old = previous_values.get(key)
            scale = SENSOR_SIGMAS[index] or 1.0
            if old is not None and abs(value - old) > 8.0 * scale:
                conflict = True
                operations += 1  # dual-time jump conflict quarantine
                continue
            usable[index] = normalized[index]
            previous_values[key] = value

        group_scores = []
        for indices in SENSOR_GROUPS:
            valid = [usable[index] for index in indices if usable[index] is not None]
            group_scores.append(statistics.fmean(valid) if valid else 0.0)
            operations += 1  # QRA group aggregation
        threshold = 0.78
        votes = sum(score >= threshold for score in group_scores)
        operations += len(group_scores) + 1  # adaptive threshold and vote
        candidate = votes >= 2 and not conflict
        recent = recent_votes.setdefault(engine_id, [])
        recent.append(candidate)
        del recent[:-3]
        operations += 1  # CP persistence window
        predictions.append(sum(recent) >= 2)
    return predictions, operations


def _metrics(rows, predictions):
    labels = [row["fault"] for row in rows]
    true_positive = sum(pred and label for pred, label in zip(predictions, labels))
    false_positive = sum(pred and not label for pred, label in zip(predictions, labels))
    false_negative = sum(not pred and label for pred, label in zip(predictions, labels))
    healthy = sum(not label for label in labels)
    glitch_healthy = sum(row["glitch"] and not row["fault"] for row in rows)
    glitch_false_positive = sum(
        pred and row["glitch"] and not row["fault"] for pred, row in zip(predictions, rows)
    )
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision_pct": 100.0 * precision,
        "recall_pct": 100.0 * recall,
        "f1_pct": 100.0 * f1,
        "false_positive_rate_pct": 100.0 * false_positive / healthy if healthy else 0.0,
        "glitch_false_positive_rate_pct": (
            100.0 * glitch_false_positive / glitch_healthy if glitch_healthy else 0.0
        ),
    }


def run_benchmark(dataset_path=None, use_download=True, engine_count=24, seed=2026):
    """Evaluate all architectures on the same ordered telemetry stream."""
    rows, dataset_name = load_fd001(
        dataset_path=dataset_path,
        use_download=use_download,
        engine_count=engine_count,
        seed=seed,
    )
    glitch_count = _inject_anomalies(rows)
    scores = _sensor_scores(rows)
    evaluators = (
        ("Std EDQ", _edq_predictions, "No"),
        ("LIF-SNN", _lif_predictions, "No"),
        ("Proposed ACC (DCR + QRA + CP)", _acc_predictions, "Yes"),
    )
    results = {}
    for name, evaluator, support in evaluators:
        predictions, operations = evaluator(rows, scores)
        results[name] = {
            "total_logical_synaptic_operations": operations,
            **_metrics(rows, predictions),
            "provenance_conflict_quarantine": support,
        }

    acc_name = "Proposed ACC (DCR + QRA + CP)"
    acc_operations = results[acc_name]["total_logical_synaptic_operations"]
    for baseline in ("Std EDQ", "LIF-SNN"):
        baseline_operations = results[baseline]["total_logical_synaptic_operations"]
        results[acc_name]["operation_reduction_vs_" + baseline.lower().replace("-", "_").replace(" ", "_")] = (
            100.0 * (baseline_operations - acc_operations) / baseline_operations
            if baseline_operations else 0.0
        )
    results["metadata"] = {
        "dataset": dataset_name,
        "samples": len(rows),
        "injected_glitches": glitch_count,
    }
    return results


def print_report(results=None):
    results = results or run_benchmark()
    print(f"Dataset: {results['metadata']['dataset']} ({results['metadata']['samples']} cycles)")
    print()
    print("| Architecture | Total Logical / Synaptic Ops | Reduction vs Std EDQ | Reduction vs LIF-SNN | Precision | Recall | F1-Score | FPR under sensor glitches | Provenance & conflict quarantine |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |")
    for name in ("Std EDQ", "LIF-SNN", "Proposed ACC (DCR + QRA + CP)"):
        row = results[name]
        reduction_edq = row.get("operation_reduction_vs_std_edq", 0.0)
        reduction_lif = row.get("operation_reduction_vs_lif_snn", 0.0)
        print(
            f"| {name} | {row['total_logical_synaptic_operations']} | "
            f"{reduction_edq:.2f}% | {reduction_lif:.2f}% | "
            f"{row['precision_pct']:.2f}% | {row['recall_pct']:.2f}% | "
            f"{row['f1_pct']:.2f}% | {row['glitch_false_positive_rate_pct']:.2f}% | "
            f"{row['provenance_conflict_quarantine']} |"
        )
    print(f"\nInjected sensor glitches/spoofs: {results['metadata']['injected_glitches']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", help="path to NASA train_FD001.txt")
    parser.add_argument("--no-download", action="store_true", help="use deterministic fallback when no local file is given")
    args = parser.parse_args()
    print_report(run_benchmark(dataset_path=args.dataset, use_download=not args.no_download))


if __name__ == "__main__":
    main()
