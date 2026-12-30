# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""Illustrative, first-order technology-normalized ACC architecture comparison.

These are explicit modeling inputs, not measurements of commercial silicon.
Replace the assumptions with workload and device measurements before using
the results for product selection or claims about competitor performance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Architecture:
    name: str
    source_nm: int
    energy_pj: float
    idle_uw: float
    wake_us: float
    area_mm2: float
    events_per_second: float
    voltage_v: float


ARCHITECTURES = (
    Architecture("ARM Cortex-M4 (periodic baseline)", 90, 120.0, 1200.0, 25.0, 1.0, 1.0e6, 1.2),
    Architecture("TinyML edge accelerator", 28, 8.0, 350.0, 8.0, 2.0, 20.0e6, 0.9),
    Architecture("Intel Loihi-class neuromorphic", 14, 23.0, 1000.0, 10.0, 60.0, 1.0e9, 0.8),
    Architecture("IBM TrueNorth-class neuromorphic", 28, 26.0, 70.0, 1.0, 4.3, 4.0e9, 0.9),
    # ACC's entries are a scenario for a small always-on event-processing tile,
    # not a measured result. State memory and external I/O are excluded.
    Architecture("ACC QRA event tile (modeled)", 28, 5.0, 15.0, 2.0, 0.5, 10.0e6, 0.9),
)

TARGET_NODES_NM = (28, 130)


def normalize(architecture: Architecture, target_nm: int) -> dict[str, float]:
    """Apply a clearly bounded geometric area / voltage scaling approximation."""
    linear_scale = target_nm / architecture.source_nm
    area_scale = linear_scale**2
    voltage_scale = (0.7 + 0.2 * target_nm / 28) / architecture.voltage_v
    energy = architecture.energy_pj * area_scale * voltage_scale**2
    idle_power = architecture.idle_uw * area_scale * voltage_scale
    area = architecture.area_mm2 * area_scale
    efficiency = architecture.events_per_second / area
    return {
        "energy": energy,
        "idle": idle_power,
        "wake": architecture.wake_us,
        "efficiency": efficiency,
    }


def format_value(value: float) -> str:
    return f"{value:.3g}"


def main() -> None:
    print("## Illustrative Architecture Comparison (technology-normalized)")
    print()
    print(
        "| Architecture | Node | Energy / event-op (pJ) | Idle power (µW) "
        "| Wake-up (µs) | Area efficiency (events/s/mm²) |"
    )
    print("|---|---:|---:|---:|---:|---:|")
    for architecture in ARCHITECTURES:
        for node_nm in TARGET_NODES_NM:
            result = normalize(architecture, node_nm)
            print(
                f"| {architecture.name} | {node_nm} nm | "
                f"{format_value(result['energy'])} | {format_value(result['idle'])} | "
                f"{format_value(result['wake'])} | {format_value(result['efficiency'])} |"
            )
    print()
    print(
        "Model only: nominal inputs are illustrative architecture-level assumptions; "
        "28/130 nm normalization scales area geometrically and energy/power using "
        "a simple voltage proxy. Wake-up latency and throughput are held constant. "
        "This is not a measured or apples-to-apples silicon benchmark."
    )


if __name__ == "__main__":
    main()
