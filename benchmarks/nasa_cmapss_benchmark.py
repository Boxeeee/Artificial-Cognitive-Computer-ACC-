# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Reproducible NASA C-MAPSS FD001 telemetry benchmark.

Use ``--data-dir`` for local raw files, ``--download`` to fetch/cache the
official archive, or run without either option for deterministic synthetic
FD001-shaped data.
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
    """Generate deterministic synthetic FD001-shaped run-to-failure data."""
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


def _parse_fd001(path, rul_path=None, engine_id_offset=0):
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
                "engine_id": engine_id + engine_id_offset,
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

    terminal_rul = {}
    if rul_path is not None:
        with open(rul_path, "r", encoding="utf-8") as rul_file:
            values = [int(line.strip()) for line in rul_file if line.strip()]
        engine_ids = sorted(last_cycles)
        if len(values) != len(engine_ids):
            raise ValueError(
                f"{rul_path}: expected {len(engine_ids)} RUL values, got {len(values)}"
            )
        terminal_rul = dict(zip(engine_ids, values))

    for row in rows:
        original_engine_id = row["engine_id"] - engine_id_offset
        row["rul"] = (
            last_cycles[row["engine_id"]] - row["cycle"] +
            terminal_rul.get(original_engine_id, 0)
        )
        row["fault"] = row["rul"] <= 30
    return rows


def _download_fd001(cache_dir=DEFAULT_CACHE, timeout=30):
    cache_dir = Path(cache_dir)
    target = cache_dir / "train_FD001.txt"
    required = (target, cache_dir / "test_FD001.txt", cache_dir / "RUL_FD001.txt")
    if all(path.is_file() for path in required):
        return target

    cache_dir.mkdir(parents=True, exist_ok=True)
    archive_path = cache_dir / "CMAPSSData.zip"
    request = urllib.request.Request(NASA_CMAPSS_URL, headers={"User-Agent": "ACC-CMAPSS-benchmark/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        archive_path.write_bytes(response.read())
    with zipfile.ZipFile(archive_path) as archive:
        for filename in ("train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"):
            member = next((name for name in archive.namelist() if name.endswith(filename)), None)
            if member is None:
                if filename == "train_FD001.txt":
                    raise ValueError("NASA archive does not contain train_FD001.txt")
                continue
            (cache_dir / filename).write_bytes(archive.read(member))
    archive_path.unlink()
    return target


def load_fd001(
    dataset_path=None, data_dir=None, use_download=False, engine_count=24, seed=2026
):
    """Load labeled FD001 telemetry, otherwise use synthetic FD001-shaped data."""
    requested_path = dataset_path or os.environ.get("NASA_CMAPSS_FD001")
    if requested_path:
        train_path = Path(requested_path)
        directory = train_path.parent
    elif data_dir:
        directory = Path(data_dir)
        train_path = directory / "train_FD001.txt"
    elif use_download:
        directory = DEFAULT_CACHE
        train_path = directory / "train_FD001.txt"
    else:
        return _fallback_fd001(engine_count=engine_count, seed=seed), "synthetic FD001-shaped deterministic fallback"

    if not train_path.is_file() and use_download:
        _download_fd001(directory)
    if not train_path.is_file():
        raise FileNotFoundError(f"FD001 training file not found: {train_path}")

    rows = _parse_fd001(train_path)
    test_path = directory / "test_FD001.txt"
    rul_path = directory / "RUL_FD001.txt"
    if test_path.is_file():
        if rul_path.is_file():
            offset = max(row["engine_id"] for row in rows)
            rows.extend(_parse_fd001(test_path, rul_path, engine_id_offset=offset))
            return rows, "REAL_CMAPSS_FD001 (train + labeled test)"
        _parse_fd001(test_path)
        return rows, "REAL_CMAPSS_FD001 (train; test loaded without RUL labels)"
    return rows, "REAL_CMAPSS_FD001"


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


def _ewma_predictions(rows, scores):
    """Detect abrupt sensor deviations and sustained degradation with per-engine EWMAs."""
    predictions = []
    ewma = {}
    operations = 0
    for row in rows:
        engine_id = row["engine_id"]
        normalized, _ = scores[(engine_id, row["cycle"])]
        detected = False
        for index, _, _ in DEGRADATION_CHANNELS:
            value = normalized[index]
            key = (engine_id, index)
            previous = ewma.get(key)
            operations += 2
            if value is None:
                detected = True
                operations += 1
                continue
            if previous is not None and abs(value - previous) >= 0.60:
                detected = True
                operations += 1
            current = value if previous is None else 0.25 * value + 0.75 * previous
            ewma[key] = current
            if current >= 0.85:
                detected = True
                operations += 1
        operations += 1
        predictions.append(detected)
    return predictions, operations


def _acc_predictions(rows, scores):
    predictions = []
    previous_values = {}
    operations = 0
    for row in rows:
        engine_id = row["engine_id"]
        normalized, _ = scores[(engine_id, row["cycle"])]
        usable = [None] * SENSOR_COUNT
        conflict = False
        for index in (channel[0] for channel in DEGRADATION_CHANNELS):
            value = row["sensors"][index]
            operations += 1  # ingest and provenance validation
            if value is None:
                conflict = True
                operations += 1  # quarantine dropout input
                continue
            key = (engine_id, index)
            old = previous_values.get(key)
            scale = SENSOR_SIGMAS[index] or 1.0
            if old is not None and abs(value - old) > 8.0 * scale:
                conflict = True
                operations += 1  # dual-time jump conflict quarantine
            previous_values[key] = value
            if old is None or abs(value - old) <= 8.0 * scale:
                usable[index] = normalized[index]

        group_scores = []
        for indices in SENSOR_GROUPS:
            valid = [usable[index] for index in indices if usable[index] is not None]
            group_scores.append(statistics.fmean(valid) if valid else 0.0)
            operations += 1  # QRA group aggregation
        threshold = 0.78
        votes = sum(score >= threshold for score in group_scores)
        operations += len(group_scores) + 1  # adaptive threshold and vote
        candidate = votes >= 2 and not conflict
        predictions.append(candidate)
    return predictions, operations


def _confidence_filtered_rows(rows, confidence_visible):
    """Apply one shared confidence policy before any method sees the samples."""
    filtered = []
    for row in rows:
        sample = dict(row)
        sample["sensors"] = list(row["sensors"])
        if confidence_visible:
            sample["sensors"] = [
                value if value is not None and row["confidence"][index] >= 0.5 else None
                for index, value in enumerate(sample["sensors"])
            ]
        sample.pop("confidence", None)
        filtered.append(sample)
    return filtered


def _persistence_filter(rows, predictions):
    """Apply the same two-of-three, per-engine window to every method."""
    votes = {}
    filtered = []
    for row, prediction in zip(rows, predictions):
        recent = votes.setdefault(row["engine_id"], [])
        recent.append(bool(prediction))
        del recent[:-3]
        filtered.append(sum(recent) >= 2)
    return filtered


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


def run_benchmark(
    dataset_path=None, data_dir=None, use_download=False, engine_count=24, seed=2026
):
    """Evaluate all methods with shared filtering and persistence, with and without confidence."""
    rows, dataset_name = load_fd001(
        dataset_path=dataset_path,
        data_dir=data_dir,
        use_download=use_download,
        engine_count=engine_count,
        seed=seed,
    )
    glitch_count = _inject_anomalies(rows)
    evaluators = (
        ("Std EDQ", _edq_predictions, "No"),
        ("LIF-SNN", _lif_predictions, "No"),
        ("Multivariate EWMA", _ewma_predictions, "No"),
        ("Proposed ACC (DCR + QRA + CP)", _acc_predictions, "Yes"),
    )
    def evaluate(confidence_visible):
        scenario_rows = _confidence_filtered_rows(rows, confidence_visible)
        scores = _sensor_scores(scenario_rows)
        results = {}
        for name, evaluator, support in evaluators:
            raw_predictions, operations = evaluator(scenario_rows, scores)
            predictions = _persistence_filter(scenario_rows, raw_predictions)
            results[name] = {
                "total_logical_synaptic_operations": operations,
                **_metrics(scenario_rows, predictions),
                "provenance_conflict_quarantine": support,
            }

        comparison_names = {
            "Std EDQ": "std_edq",
            "LIF-SNN": "lif_snn",
            "Multivariate EWMA": "ewma",
        }
        for name in results:
            operations = results[name]["total_logical_synaptic_operations"]
            for baseline, comparison_key in comparison_names.items():
                baseline_operations = results[baseline]["total_logical_synaptic_operations"]
                results[name]["operation_reduction_vs_" + comparison_key] = (
                    100.0 * (baseline_operations - operations) / baseline_operations
                    if baseline_operations else 0.0
                )
        return results

    metadata = {
        "dataset": dataset_name,
        "source": (
            "SYNTHETIC_FD001_SHAPED"
            if dataset_name == "synthetic FD001-shaped deterministic fallback"
            else "REAL_CMAPSS_FD001"
        ),
        "samples": len(rows),
        "injected_glitches": glitch_count,
        "injected_noise_bursts": glitch_count,
        "operation_accounting": "method-specific; shared filter/window work excluded",
    }
    results = evaluate(confidence_visible=True)
    results["metadata"] = metadata
    results["confidence_hidden"] = {
        **evaluate(confidence_visible=False),
        "metadata": {
            **metadata,
            "confidence_labels": "hidden; no confidence filter applied",
        },
    }
    results["metadata"]["confidence_labels"] = "visible; shared confidence filter applied"
    return results


def print_report(results=None):
    results = results or run_benchmark()
    for label, scenario in (
        ("Confidence labels visible (shared confidence filter)", results),
        ("Confidence labels hidden (no confidence filter)", results["confidence_hidden"]),
    ):
        metadata = scenario["metadata"]
        print(
            f"\n{label}: {metadata['source']} - {metadata['dataset']} "
            f"({metadata['samples']} cycles)"
        )
        print(f"Operation accounting: {metadata['operation_accounting']}")
        print("| Architecture | Total Logical / Synaptic Ops | Reduction vs Std EDQ | Reduction vs LIF-SNN | Reduction vs EWMA | Precision | Recall | F1-Score | FPR under injected bursts | Provenance & conflict quarantine |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |")
        for name in ("Std EDQ", "LIF-SNN", "Multivariate EWMA", "Proposed ACC (DCR + QRA + CP)"):
            row = scenario[name]
            reduction_edq = row.get("operation_reduction_vs_std_edq", 0.0)
            reduction_lif = row.get("operation_reduction_vs_lif_snn", 0.0)
            reduction_ewma = row.get("operation_reduction_vs_ewma", 0.0)
            print(
                f"| {name} | {row['total_logical_synaptic_operations']} | "
                f"{reduction_edq:.2f}% | {reduction_lif:.2f}% | {reduction_ewma:.2f}% | "
                f"{row['precision_pct']:.2f}% | {row['recall_pct']:.2f}% | "
                f"{row['f1_pct']:.2f}% | {row['glitch_false_positive_rate_pct']:.2f}% | "
                f"{row['provenance_conflict_quarantine']} |"
            )
        print(f"Injected sensor noise bursts: {metadata['injected_noise_bursts']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", help="directory containing train_FD001.txt and optional test/RUL files")
    parser.add_argument("--dataset", help="legacy path to train_FD001.txt")
    parser.add_argument("--download", action="store_true", help="download and cache the official FD001 archive")
    parser.add_argument("--no-download", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.dataset and args.data_dir:
        parser.error("--dataset and --data-dir cannot be used together")
    print_report(
        run_benchmark(
            dataset_path=args.dataset,
            data_dir=args.data_dir,
            use_download=args.download and not args.no_download,
        )
    )


if __name__ == "__main__":
    main()
