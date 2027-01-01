"""Intel Berkeley Lab temperature telemetry study.

The script uses the publicly described Intel Berkeley Lab dataset and does not
fall back to generated data. If its raw inputs cannot be obtained, it prints a
clear no-results message and exits unsuccessfully.
"""

import argparse
import gzip
import math
import random
import statistics
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from experiments.evidence_study import METHODS


DATA_URL = "https://db.csail.mit.edu/labdata//data.txt.gz"
LOCATIONS_URL = "https://db.csail.mit.edu/labdata//mote_locs.txt"
DEFAULT_DATA_DIR = Path.home() / ".cache" / "intel-berkeley-lab"
BASELINE_START = datetime(2004, 2, 28)
BASELINE_END = datetime(2004, 3, 2)
TUNE_START = datetime(2004, 3, 2)
TUNE_END = datetime(2004, 3, 4)
TEST_START = datetime(2004, 3, 4)
TEST_END = datetime(2004, 3, 9)


def _download(url, path):
    request = urllib.request.Request(
        url, headers={"User-Agent": "ACC-Intel-Lab-study/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        path.write_bytes(response.read())


def _ensure_data(data_dir, download):
    data_dir = Path(data_dir)
    data_path = data_dir / "data.txt.gz"
    locations_path = data_dir / "mote_locs.txt"
    missing = [path for path in (data_path, locations_path) if not path.is_file()]
    if missing and download:
        data_dir.mkdir(parents=True, exist_ok=True)
        for path, url in ((data_path, DATA_URL), (locations_path, LOCATIONS_URL)):
            if not path.is_file():
                _download(url, path)
    missing = [path for path in (data_path, locations_path) if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "required Intel Berkeley Lab inputs missing: "
            + ", ".join(str(path) for path in missing)
        )
    return data_path, locations_path


def _read_locations(path):
    locations = {}
    with open(path, encoding="utf-8") as source:
        for line in source:
            fields = line.split()
            if len(fields) < 3:
                continue
            try:
                sensor_id = int(fields[0])
                x, y = float(fields[1]), float(fields[2])
            except ValueError:
                continue
            locations[sensor_id] = (x, y)
    if not locations:
        raise ValueError(f"{path} contains no sensor locations")
    return locations


def _read_records(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    records = []
    with opener(path, "rt", encoding="utf-8") as source:
        for line in source:
            fields = line.split()
            if len(fields) < 8:
                continue
            try:
                timestamp = datetime.strptime(
                    fields[0] + " " + fields[1], "%Y-%m-%d %H:%M:%S"
                )
                epoch = int(fields[2])
                sensor_id = int(fields[3])
                temperature = float(fields[4])
                voltage = float(fields[7])
            except ValueError:
                continue
            if voltage >= 2.4 and -10.0 < temperature < 50.0:
                records.append((timestamp, epoch, sensor_id, temperature))
    if not records:
        raise ValueError(f"{path} contains no readings after the voltage/temperature filter")
    return records


def _residual_frames(records):
    by_epoch = defaultdict(dict)
    for timestamp, epoch, sensor_id, temperature in records:
        by_epoch[(timestamp.date(), epoch)].setdefault(sensor_id, []).append(
            (timestamp, temperature)
        )

    relative = {}
    for epoch_key, sensor_values in by_epoch.items():
        sensor_temperatures = {
            sensor_id: statistics.median(value for _, value in samples)
            for sensor_id, samples in sensor_values.items()
        }
        epoch_median = statistics.median(sensor_temperatures.values())
        for sensor_id, samples in sensor_values.items():
            timestamp = samples[0][0]
            relative[(epoch_key, sensor_id)] = (
                timestamp,
                sensor_temperatures[sensor_id] - epoch_median,
            )

    offset_samples = defaultdict(list)
    for (epoch_key, sensor_id), (timestamp, residual) in relative.items():
        if BASELINE_START <= timestamp < BASELINE_END:
            offset_samples[(sensor_id, timestamp.hour)].append(residual)
    offsets = {
        key: statistics.median(values) for key, values in offset_samples.items()
    }

    frames = []
    for epoch_key in sorted(by_epoch):
        readings = {}
        timestamps = []
        for sensor_id in by_epoch[epoch_key]:
            timestamp, residual = relative[(epoch_key, sensor_id)]
            offset = offsets.get((sensor_id, timestamp.hour))
            if offset is not None:
                readings[sensor_id] = residual - offset
                timestamps.append(timestamp)
        if readings:
            frames.append((min(timestamps), readings))
    return frames


def _neighbors(locations):
    sensor_ids = sorted(locations)
    graph = {sensor_id: [] for sensor_id in sensor_ids}
    for index, sensor_id in enumerate(sensor_ids):
        x, y = locations[sensor_id]
        for other in sensor_ids[index + 1 :]:
            ox, oy = locations[other]
            if math.hypot(x - ox, y - oy) <= 6.0:
                graph[sensor_id].append(other)
                graph[other].append(sensor_id)
    return {sensor_id: sorted(neighbors) for sensor_id, neighbors in graph.items()}


def _connected_region(graph, rng, size):
    root = rng.choice(sorted(graph))
    region = {root}
    while len(region) < size:
        frontier = sorted(
            {neighbor for node in region for neighbor in graph[node]} - region
        )
        if not frontier:
            raise ValueError("the <=6 m sensor graph cannot provide the requested connected region")
        region.add(rng.choice(frontier))
    return region


def _injection_plan(graph, region_size, seed):
    rng = random.Random(seed)
    if region_size is None:
        region_size = rng.randint(3, 8)
    region = _connected_region(graph, rng, region_size)
    remaining = set(graph) - region
    isolated = []
    for candidate in sorted(remaining):
        if (
            not (set(graph[candidate]) & region)
            and not any(candidate in graph[chosen] for chosen in isolated)
        ):
            isolated.append(candidate)
        if len(isolated) == 3:
            break
    if len(isolated) != 3:
        raise ValueError("the sensor graph cannot provide three isolated severe faults")
    isolated_neighborhood = {
        neighbor
        for sensor_id in isolated
        for neighbor in graph[sensor_id]
    }
    healthy = remaining - set(isolated) - isolated_neighborhood
    hot = sorted(healthy)[:3]
    warm = sorted(healthy - set(hot))
    if len(hot) != 3 or len(warm) < 3:
        raise ValueError("the sensor graph has too few non-fault sensors for the requested glitches")
    return region, set(isolated), hot, warm


def _scenario(frames, graph, region_size=None, hot_count=3, warm_count=3, seed=2718):
    region, severe, hot, warm = _injection_plan(graph, region_size, seed)
    output = []
    for frame_index, (timestamp, source_readings) in enumerate(frames):
        readings = dict(source_readings)
        truth = set()
        for sensor_id in region:
            if sensor_id in readings:
                readings[sensor_id] += random.Random(
                    f"{seed}-{frame_index}-{sensor_id}-region"
                ).uniform(3.0, 6.0)
                truth.add(sensor_id)
        for sensor_id in severe:
            if sensor_id in readings:
                readings[sensor_id] += random.Random(
                    f"{seed}-{frame_index}-{sensor_id}-severe"
                ).uniform(10.0, 20.0)
                truth.add(sensor_id)
        if timestamp == frames[0][0]:
            for sensor_id in hot[:hot_count]:
                if sensor_id in readings:
                    readings[sensor_id] += random.Random(
                        f"{seed}-{sensor_id}-hot"
                    ).uniform(8.0, 14.0)
            for sensor_id in warm[:warm_count]:
                if sensor_id in readings:
                    readings[sensor_id] += random.Random(
                        f"{seed}-{sensor_id}-warm"
                    ).uniform(3.0, 6.0)
        sensor_ids = sorted(readings)
        index_by_sensor = {sensor_id: index for index, sensor_id in enumerate(sensor_ids)}
        active_graph = [
            [
                index_by_sensor[neighbor]
                for neighbor in graph[sensor_id]
                if neighbor in index_by_sensor
            ]
            for sensor_id in sensor_ids
        ]
        output.append((
            active_graph,
            [readings[sensor_id] for sensor_id in sensor_ids],
            {index_by_sensor[sensor_id] for sensor_id in truth if sensor_id in index_by_sensor},
        ))
    return output


def _dated(frames, start, end):
    return [(timestamp, frame) for timestamp, frame in frames if start <= timestamp < end]


def _evaluate(method, parameters, frames):
    tp = fp = fn = operations = 0
    for graph, readings, truth in frames:
        alarmed, ops = method(graph, readings, *parameters)
        tp += len(alarmed & truth)
        fp += len(alarmed - truth)
        fn += len(truth - alarmed)
        operations += ops
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1, operations


def run_study(data_dir=DEFAULT_DATA_DIR, download=True, seed=2718):
    data_path, locations_path = _ensure_data(data_dir, download)
    locations = _read_locations(locations_path)
    records = [
        record for record in _read_records(data_path) if record[2] in locations
    ]
    graph = _neighbors(locations)
    frames = _residual_frames(records)
    tune_pairs = _dated(frames, TUNE_START, TUNE_END)
    test_pairs = _dated(frames, TEST_START, TEST_END)
    tune_frames = _scenario(tune_pairs, graph, seed=seed)
    test_frames = _scenario(test_pairs, graph, seed=seed)
    if not tune_frames or not test_frames:
        raise ValueError("the downloaded data does not cover both tune and test date ranges")
    tuned = {}
    for name, (method, parameter_grid) in METHODS.items():
        best_parameters = max(
            parameter_grid,
            key=lambda parameters: statistics.fmean(
                _evaluate(method, parameters, [frame])[2] for frame in tune_frames
            ),
        )
        tuned[name] = (method, best_parameters)

    print(
        "Dataset credit: Intel Berkeley Research Lab dataset authors; "
        "named author attribution needs verification against the source page."
    )
    print("https://db.csail.mit.edu/labdata//labdata.html")
    print("Readings filtered by the specified voltage and temperature bounds.")
    print("Residual subtracts the all-sensor epoch median and baseline sensor/hour offset.")
    print("Neighbors are sensors within 6 m; all four methods use the same graph and frames.")
    print("Tune interval: 2004-03-02 through 2004-03-03; test interval: 2004-03-04 through 2004-03-08.")
    print("\n| Test condition | Method | Precision | Recall | F1 | Logical operations |")
    print("|---|---|---:|---:|---:|---:|")
    conditions = (
        ("3 hot + 3 warm glitches", dict()),
        ("No glitches", {"hot_count": 0, "warm_count": 0}),
        ("Warm glitches x3", {"warm_count": 9}),
        ("Fault region of 2 sensors", {"region_size": 2}),
    )
    outputs = {}
    for label, overrides in conditions:
        cases = _scenario(test_pairs, graph, seed=seed, **overrides)
        for name, (method, parameters) in tuned.items():
            tp = fp = fn = operations = 0
            for active_graph, readings, truth in cases:
                alarmed, ops = method(active_graph, readings, *parameters)
                tp += len(alarmed & truth)
                fp += len(alarmed - truth)
                fn += len(truth - alarmed)
                operations += ops
            precision = tp / (tp + fp) if tp + fp else 0.0
            recall = tp / (tp + fn) if tp + fn else 0.0
            f1 = (
                2 * precision * recall / (precision + recall)
                if precision + recall else 0.0
            )
            outputs[(label, name)] = (precision, recall, f1, operations)
            print(
                f"| {label} | {name} | {precision:.4f} | {recall:.4f} | "
                f"{f1:.4f} | {operations} |"
            )
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="use only data.txt.gz and mote_locs.txt already in --data-dir",
    )
    args = parser.parse_args()
    try:
        run_study(args.data_dir, download=not args.no_download)
    except (OSError, ValueError, urllib.error.URLError) as error:
        print(
            f"No results: Intel Berkeley Lab data could not be obtained or processed: {error}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
