#!/usr/bin/env bash
# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"
reports_dir="$repo_root/hardware/reports"
top="${TOP_MODULE:-acc_fpga_top}"
node_count="${NODE_COUNT:-4}"
lut_delay_ns="${LUT_DELAY_NS:-0.20}"
report="$(mktemp)"
log="$(mktemp)"
trap 'rm -f "$report" "$log"' EXIT
mkdir -p "$reports_dir"

if ! command -v yosys >/dev/null 2>&1; then
    echo "error: Yosys is required (install Yosys with the Xilinx-7 synthesis pass)" >&2
    exit 127
fi

if ! yosys -p "read_verilog -sv $repo_root/hardware/qra_node_unit.sv $script_dir/acc_fpga_top.sv; chparam -set NODE_COUNT $node_count $top; synth_xilinx -family xc7 -top $top -flatten -run begin:map_luts; ltp -noff; synth_xilinx -family xc7 -top $top -flatten -run map_luts:check; tee -o $report stat -json" >"$log" 2>&1; then
    cat "$log" >&2
    exit 1
fi

python3 - "$report" "$log" "$top" "$node_count" "$lut_delay_ns" <<'PY' | tee "$reports_dir/yosys_utilization.rpt"
import json
import re
import sys

report_path, log_path, top, node_count, lut_delay = sys.argv[1:]
with open(report_path, encoding="utf-8") as report_file:
    report = json.load(report_file)
with open(log_path, encoding="utf-8") as log_file:
    log = log_file.read()

modules = report.get("modules", {})
top_module = next(
    (details for name, details in modules.items() if name.lstrip("\\") == top),
    None,
)
if top_module is None:
    raise SystemExit(f"error: Yosys JSON report does not contain top module {top}")

cell_counts = top_module.get("num_cells_by_type", {})
lut_count = sum(int(count) for name, count in cell_counts.items() if re.fullmatch(r"LUT[1-6]", name))
ff_count = sum(int(count) for name, count in cell_counts.items() if re.fullmatch(r"FD[A-Z0-9]+", name))
depth_match = re.search(r"Longest topological path .*?\(length=(\d+)\)", log)
if depth_match is None:
    raise SystemExit("error: Yosys ltp did not report a combinational path depth")

logic_depth = int(depth_match.group(1))
estimated_delay = logic_depth * float(lut_delay)
target_period = 10.0
print(f"Top module: {top}")
print(f"QRA node instances: {node_count}")
print(f"Mapped Xilinx-7 LUTs: {lut_count}")
print(f"Mapped flip-flops: {ff_count}")
print(f"Longest combinational path: {logic_depth} pre-LUT-map logic levels")
print(
    f"Critical-path proxy: {estimated_delay:.2f} ns "
    f"({lut_delay} ns/level assumption; not placement/routing STA)"
)
margin = target_period - estimated_delay
print(
    f"Proxy vs 100 MHz / 10.00 ns target: "
    f"{'within budget' if margin >= 0 else 'over budget'} ({margin:+.2f} ns)"
)
PY
