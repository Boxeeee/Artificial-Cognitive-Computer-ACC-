# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Deterministic noisy acoustic/vibration spatiotemporal fusion benchmark."""

import random


TIME_BINS = 12
NOISE_SIGMA = 0.9
EVENT_THRESHOLD = 0.5
SAMPLES_PER_CLASS = 1000


def pattern_templates() -> tuple[tuple[list[float], list[float]], ...]:
    """Create two temporal motifs with complementary acoustic/vibration cues."""
    quiet = [0.0] * TIME_BINS
    early = quiet.copy()
    late = quiet.copy()
    early[2:4] = [1.0, 0.8]
    late[8:10] = [1.0, 0.8]
    return ((early, late), (late, early))


def noisy_sample(
    rng: random.Random, template: tuple[list[float], list[float]]
) -> tuple[list[float], list[float]]:
    return tuple(
        [value + rng.gauss(0.0, NOISE_SIGMA) for value in stream]
        for stream in template
    )


def nearest_template(
    sample: tuple[list[float], list[float]],
    templates: tuple[tuple[list[float], list[float]], ...],
    modalities: tuple[int, ...],
) -> int:
    distances = []
    for acoustic, vibration in templates:
        expected = (acoustic, vibration)
        distances.append(
            sum(
                (sample[index][time] - expected[index][time]) ** 2
                for index in modalities
                for time in range(TIME_BINS)
            )
        )
    return min(range(len(distances)), key=distances.__getitem__)


def main() -> None:
    rng = random.Random(20261230)
    templates = pattern_templates()
    correct = {"acoustic": 0, "vibration": 0, "fusion": 0}
    total = 2 * SAMPLES_PER_CLASS
    observed_events = 0
    for label, template in enumerate(templates):
        for _ in range(SAMPLES_PER_CLASS):
            noisy = noisy_sample(rng, template)
            observed_events += sum(
                abs(value) >= EVENT_THRESHOLD for stream in noisy for value in stream
            )
            # QRA-style thresholding suppresses low-amplitude samples before
            # temporal evidence is fused across the two sensor streams.
            sample = tuple(
                [value if abs(value) >= EVENT_THRESHOLD else 0.0 for value in stream]
                for stream in noisy
            )
            for name, modalities in (
                ("acoustic", (0,)),
                ("vibration", (1,)),
                ("fusion", (0, 1)),
            ):
                correct[name] += nearest_template(sample, templates, modalities) == label

    accuracy = {name: value / total for name, value in correct.items()}
    if accuracy["fusion"] <= max(accuracy["acoustic"], accuracy["vibration"]):
        raise AssertionError("multimodal fusion did not outperform either single stream")

    print("ACC multimodal spatiotemporal pattern recognition")
    print(f"Samples: {total}; bins/stream: {TIME_BINS}; Gaussian noise σ={NOISE_SIGMA}")
    print(
        f"QRA-style event gate: |sample| ≥ {EVENT_THRESHOLD}; "
        f"active inputs {observed_events}/{total * 2 * TIME_BINS} "
        f"({observed_events / (total * 2 * TIME_BINS):.1%})"
    )
    print("| Input streams | Accuracy |")
    print("|---|---:|")
    print(f"| Acoustic only | {accuracy['acoustic']:.1%} |")
    print(f"| Vibration only | {accuracy['vibration']:.1%} |")
    print(f"| Acoustic + vibration fusion | {accuracy['fusion']:.1%} |")
    print(
        "Synthetic nearest-template reference; deterministic and uncalibrated. "
        "Both modalities share the same temporal class motifs with complementary "
        "sensor signatures; fusion combines evidence without changing the ACC hardware."
    )


if __name__ == "__main__":
    main()
