# Hardware PPA Reports

The synthesis and physical-design scripts write summary artifacts here:

- `yosys_utilization.rpt` — Xilinx-7 mapped LUT/flip-flop counts and a
  pre-LUT-map combinational-depth timing proxy. The delay proxy is not
  placement/routing static timing analysis.
- `openroad_ppa_summary.txt` — OpenROAD-flow-scripts sky130hd area, estimated
  maximum frequency, and estimated power when the flow exports those metrics.

Values marked unavailable indicate that the flow did not emit a corresponding
metric. These are tool-flow estimates, not measured fabricated-silicon results.

| Flow / target | Area (um²) | Max Frequency (MHz) | Estimated Power (mW) | Notes |
|---|---:|---:|---:|---|
| FPGA / Xilinx-7 | — | — | — | Utilization report provides LUT/FF counts and a timing proxy |
| ASIC / sky130hd | — | — | — | Populate from `openroad_ppa_summary.txt` |
