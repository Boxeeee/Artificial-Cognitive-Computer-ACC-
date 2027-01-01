# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Illustrative sparse-telemetry energy and latency architecture scenarios.

Inputs are explicit scenario assumptions, not measurements of commercial
silicon. No scenario represents or predicts the performance of a named chip.
The event-driven figures model one cognitive/synaptic event; replace them
with measured workload and device data before drawing product conclusions.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Architecture:
    name: str
    category: str
    source_nm: int
    energy_pj_per_event: float
    idle_uw: float
    wake_us: float
    area_mm2: float
    service_events_per_second: float
    voltage_v: float
    polling_interval_us: float | None = None


ARCHITECTURES = (
    Architecture(
        "Modeled periodic MCU", "Periodic MCU scenario", 90, 120.0, 1200.0, 0.0,
        1.0, 1.0e6, 1.2, polling_interval_us=1000.0,
    ),
    Architecture(
        "TinyML edge accelerator", "Event-triggered accelerator", 28, 8.0,
        350.0, 8.0, 2.0, 20.0e6, 0.9,
    ),
    Architecture(
        "Modeled SNN scenario A", "Event-driven neuromorphic", 14, 23.0, 1000.0,
        10.0, 60.0, 1.0e9, 0.8,
    ),
    Architecture(
        "Modeled SNN scenario B", "Event-driven neuromorphic", 28, 26.0,
        70.0, 1.0, 4.3, 4.0e9, 0.9,
    ),
    Architecture(
        "ACC QRA event tile", "Event-driven cognitive", 28, 5.0, 15.0,
        2.0, 0.5, 10.0e6, 0.9,
    ),
)

TARGET_NODES_NM = (28, 130)
SPARSE_TELEMETRY_EVENTS_PER_SECOND = 1_000.0


def normalize(architecture: Architecture, target_nm: int) -> dict[str, float]:
    """Apply a first-order area/voltage scaling, retaining explicit caveats."""
    linear_scale = target_nm / architecture.source_nm
    area_scale = linear_scale**2
    voltage_scale = (0.7 + 0.2 * target_nm / 28) / architecture.voltage_v
    energy = architecture.energy_pj_per_event * area_scale * voltage_scale**2
    idle_power = architecture.idle_uw * area_scale * voltage_scale
    area = architecture.area_mm2 * area_scale
    efficiency = architecture.service_events_per_second / area

    service_latency_us = 1_000_000.0 / architecture.service_events_per_second
    if architecture.polling_interval_us is not None:
        latency = architecture.polling_interval_us / 2.0 + service_latency_us
    else:
        latency = architecture.wake_us + service_latency_us

    return {
        "energy": energy,
        "idle": idle_power,
        "latency": latency,
        "efficiency": efficiency,
    }


def format_value(value: float) -> str:
    return f"{value:.3g}"


def main() -> None:
    print("## Sparse-Telemetry Architecture Model (illustrative, technology-normalized)")
    print(f"Workload: {SPARSE_TELEMETRY_EVENTS_PER_SECOND:g} events/s")
    print()
    print(
        "| Architecture | Processing class | Node | Energy / cognitive or synaptic "
        "event (pJ) | Latency (µs) | Idle power (µW) |"
    )
    print("|---|---|---:|---:|---:|---:|")
    for architecture in ARCHITECTURES:
        for node_nm in TARGET_NODES_NM:
            result = normalize(architecture, node_nm)
            print(
                f"| {architecture.name} | {architecture.category} | {node_nm} nm | "
                f"{format_value(result['energy'])} | {format_value(result['latency'])} | "
                f"{format_value(result['idle'])} |"
            )
    print()
    print(
        "Model only: event-driven latency is wake-up plus one event's service "
        "time; the periodic MCU assumes a 1 ms polling interval and uniformly "
        "timed arrivals. Queueing, memory, sensor I/O, and shared-system costs "
        "are excluded. Sparse-load arrival rate is well below each modeled "
        "service capacity. Process-node scaling is a first-order area/voltage "
        "proxy and does not represent matched silicon measurements."
    )
    print(
        "All architecture parameters are assumptions; no scenario maps to or "
        "makes a performance claim about a commercial processor."
    )


if __name__ == "__main__":
    main()
