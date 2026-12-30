#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CONFIG="$ROOT/hardware/openroad/config.mk"
BUILD_DIR="$ROOT/hardware/openroad/build"
REPORT_DIR="$ROOT/hardware/reports"
FLOW_DIR="${OPENROAD_FLOW_DIR:-}"
IMAGE="${OPENROAD_FLOW_IMAGE:-openroad/flow-scripts:latest}"

if [[ -z "$FLOW_DIR" ]]; then
    for candidate in "$ROOT/OpenROAD-flow-scripts" "$HOME/OpenROAD-flow-scripts" /OpenROAD-flow-scripts; do
        if [[ -f "$candidate/flow/Makefile" ]]; then
            FLOW_DIR="$candidate"
            break
        fi
    done
fi

mkdir -p "$BUILD_DIR" "$REPORT_DIR"
if [[ -n "$FLOW_DIR" ]]; then
    if [[ ! -f "$FLOW_DIR/flow/Makefile" ]]; then
        echo "OPENROAD_FLOW_DIR must point to an OpenROAD-flow-scripts checkout" >&2
        exit 2
    fi
    make -C "$FLOW_DIR/flow" DESIGN_CONFIG="$CONFIG" WORK_HOME="$BUILD_DIR"
elif command -v docker >/dev/null 2>&1; then
    if ! docker info >/dev/null 2>&1; then
        echo "Docker is installed but its daemon is unavailable; start Docker and retry." >&2
        exit 2
    fi
    docker run --rm \
        -v "$ROOT:/work" \
        -w /OpenROAD-flow-scripts/flow \
        "$IMAGE" make DESIGN_CONFIG=/work/hardware/openroad/config.mk \
        WORK_HOME=/work/hardware/openroad/build
else
    echo "Install OpenROAD-flow-scripts and set OPENROAD_FLOW_DIR, or install Docker." >&2
    exit 2
fi

python3 - "$ROOT" <<'PY' | tee "$REPORT_DIR/openroad_ppa_summary.txt"
import glob
import json
import os
import sys

root = sys.argv[1]
patterns = (
    os.path.join(root, "hardware", "openroad", "build", "reports", "sky130hd", "qra_node_unit", "base", "*.json"),
    os.path.join(root, "hardware", "openroad", "build", "logs", "sky130hd", "qra_node_unit", "base", "*.json"),
)
files = sorted({path for pattern in patterns for path in glob.glob(pattern)})
metrics = {}
for path in files:
    try:
        with open(path, encoding="utf-8") as report:
            data = json.load(report)
    except (OSError, ValueError):
        continue
    metrics.update(data)

def metric(*names):
    return next((metrics[name] for name in names if name in metrics), None)

area = metric("design__instance__area")
wns = metric("timing__setup__ws", "timing__setup__ws__corner")
total_power = metric("power__total", "power__total__corner")
leakage = metric("power__leakage", "power__leakage__corner")
period = 10.0
max_frequency = 1000.0 / (period - float(wns)) if wns is not None and period - float(wns) > 0 else None
print("OpenROAD physical-design summary (sky130hd)")
print(f"Area: {area if area is not None else 'unavailable'} um^2")
print(f"Max Frequency: {max_frequency if max_frequency is not None else 'unavailable'} MHz")
print(
    "Estimated Power: "
    f"{float(total_power) * 1e3 if total_power is not None else 'unavailable'} mW"
)
print(f"WNS: {wns if wns is not None else 'unavailable'} ns")
print(
    "Leakage Power: "
    f"{float(leakage) * 1e3 if leakage is not None else 'unavailable'} mW"
)
if not files:
    print("  No OpenROAD JSON metrics found; inspect the flow reports above.")
PY
