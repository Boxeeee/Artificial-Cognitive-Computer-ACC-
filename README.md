# Artificial Cognitive Computer (ACC) — Version 3.3.0

**An Event-Driven, Context-Aware Cognitive Computing Architecture**  
**Author:** BOX | **ORCID:** https://orcid.org/0009-0004-8118-3626 | **Contact:** Boxeee@proton.me
**License:** Documentation is CC BY 4.0; `.py`, `.sv`, and `.v` source files are Apache-2.0.

> **Status & Scope:** This repository hosts the unified Version 3.3.0 technical whitepaper, formal operational semantics, reproducible Python simulations (including paired statistical fault-detection studies and asynchronous actor-based distributed quiescence), and synthesizable SystemVerilog RTL modules verified with Icarus Verilog and Yosys. It does not claim a fabricated silicon chip or calibrated hardware energy measurements.

---

## Licensing and Attribution

Copyright (c) 2026 BOX

Use of this repository is subject to the licensing terms in
[`LICENSE.md`](./LICENSE.md). Documentation is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), while Python,
SystemVerilog, and Verilog source code is licensed under the
[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

Attribution: **BOX**, ORCID **https://orcid.org/0009-0004-8118-3626**.

---

## Core Documentation

* **[ACC_Whitepaper_V3_3_0_Final.pdf](./docs/ACC_Whitepaper_V3_3_0_Final.pdf)** — Primary architectural specification, formal math, related work, benchmarks, analytical energy model, and RTL verification.
* **[ACC_Formal_Model_and_Math.md](./docs/ACC_Formal_Model_and_Math.md)** — Markdown source for DCR 6-tuple semantics, adaptive thresholding, cycle prevention, and five-term energy equations.

---

## Architectural Overview

ACC organizes computation around four core dimensions supported by a cross-cutting **Shared Infrastructure**:

1. **DCR (Dynamic Cognitive Representation):** Models entities, properties, typed relations, states, events, and contexts with dual-time auditing ($t_{valid}$ vs. $t_{record}$) and epistemic conflict quarantine.
2. **CP (Cognitive Processing):** Enforces strict separation between *Inference*, independent *Evaluation*, *Decision*, and a policy-controlled *Execution Gate*.
3. **QRA (Quiescent Reactive Architecture):** Maintains nodes in a default low-activity quiescent state, waking localized neighborhoods only when events exceed adaptive relevance thresholds ($\Theta_i(t)$) while bypassing damping for safety-critical alerts ($U_k \ge U_{crit}$).
4. **PE (Physical Execution):** A time-multiplexed physical GALS processing element (PE) accepts a `node_id` context and serves up to $M = 2^{NODE\_ID\_WIDTH}$ virtual nodes (1,024 at the default width of 10). Node-local persistent state is held in an external/tile ReRAM, MRAM, or SRAM; the PE returns `node_id_out` with forwarded work so the tile can select that state. Sharing one PE amortizes its logic area and static leakage across those virtual nodes, at the cost of serializing their service.

---

## Reproducible Benchmark Results

These are synthetic software-model results, not field measurements or
hardware-energy estimates. The default C-MAPSS data is labeled **synthetic
FD001-shaped**. Shared preprocessing applies the confidence filter to every
method, and all methods receive the same two-of-three temporal decision
window. The benchmark also reports a separate run with confidence labels
hidden from every method.

### Synthetic industrial telemetry

All methods receive the same generated sensor values and fault labels. The
logical-operation model counts each method's declared work; it is not a
hardware instruction or energy measurement.

| Method | Logical operations | Recall | Precision | False-positive rate |
|---|---:|---:|---:|---:|
| ACC | 31,502 | 99.72% | 94.23% | 2.39% |
| Periodic polling | 45,000 | 99.93% | 89.90% | 4.40% |
| Std EDQ | 75,510 | 99.93% | 89.90% | 4.40% |

ACC uses fewer modeled operations but has lower recall than both polling and
Std EDQ in this run. Std EDQ's accounting is higher than polling because each
changed channel incurs change detection, queue enqueue/dequeue, and event
classification; polling counts a fixed aggregate read/check/decision.

### NASA C-MAPSS synthetic FD001-shaped benchmark

The original comparison gave ACC confidence labels and temporal persistence
that baselines did not receive. The corrected report applies the same
confidence filtering and two-of-three persistence to every method. Values
below were printed by `python -m benchmarks.nasa_cmapss_benchmark`.
Operation totals include method-specific work only; shared filtering and
persistence overhead is excluded equally for all methods.

**Confidence labels visible (shared filter):**

| Method | Logical operations | Precision | Recall | F1 | Glitch FPR |
|---|---:|---:|---:|---:|---:|
| Std EDQ | 99,536 | 44.85% | 100.00% | 61.92% | 1.39% |
| LIF-SNN | 315,181 | 38.50% | 93.41% | 54.53% | 5.09% |
| Multivariate EWMA | 87,637 | 73.18% | 89.11% | 80.36% | 55.56% |
| ACC | 70,088 | 86.19% | 97.31% | 91.41% | 0.00% |

**Confidence labels hidden (no confidence filter):**

| Method | Logical operations | Precision | Recall | F1 | Glitch FPR |
|---|---:|---:|---:|---:|---:|
| Std EDQ | 99,750 | 42.34% | 100.00% | 59.50% | 34.72% |
| LIF-SNN | 315,260 | 38.87% | 97.45% | 55.58% | 5.09% |
| Multivariate EWMA | 87,490 | 86.55% | 89.11% | 87.81% | 0.00% |
| ACC | 70,021 | 86.19% | 97.31% | 91.41% | 0.00% |

These numbers describe only the deterministic synthetic data and the stated
operation model. ACC recall is below Std EDQ in both confidence scenarios and
below LIF-SNN when confidence labels are hidden; hidden-label ACC precision is
also below EWMA. They do not establish performance on field telemetry.

### Observed losses in other synthetic studies

The executed fault-detection study reports ACC propagation F1 **0.552** versus
the neighbor rule's **0.617**, with mean logical operations **313.3** versus
**154.9**. The evidence-study stress test reports ACC cluster F1 **0.666**
versus Two-path **0.709** for its 2-node fault condition. These losing conditions
are retained rather than tuned away.

### Real telemetry study status

`experiments/real_data_study.py` is configured for the Intel Berkeley Lab
dataset (`data.txt.gz` and sensor locations). Its authors are credited by the
dataset project; author names and the primary source page still need
verification. No results are reported: this environment could not resolve
`db.csail.mit.edu`, so the raw dataset could not be downloaded. The script does
not substitute synthetic data. Run it with `--data-dir` pointing to both raw
files when they are available.

### Architecture assumptions

`benchmarks/competitor_benchmark.py` reports an illustrative scenario model
whose inputs are assumptions. No scenario represents or predicts the
performance of a named commercial processor, and no claim of beating real
silicon is made.

---

## Quick Start & Reproducibility

Install the pinned Python dependencies, then run the test suite:

```sh
pip install -r requirements.txt
pytest tests/
```

Run the NASA C-MAPSS benchmark. Without options it uses deterministic synthetic
FD001-shaped data; use `--data-dir` for locally downloaded data or `--download`
to fetch/cache the official data:

```sh
python -m benchmarks.nasa_cmapss_benchmark
python -m benchmarks.nasa_cmapss_benchmark --data-dir /path/to/CMAPSSData
python -m benchmarks.nasa_cmapss_benchmark --download
```

Development reports and bounded synthetic scalability studies:

```sh
python -m benchmarks.scalability_ablation
python -m experiments.distributed_quiescence_sim
```

See [`docs/GAP_ANALYSIS_V3_4.md`](./docs/GAP_ANALYSIS_V3_4.md),
[`docs/FORMAL_VERIFICATION_PLAN.md`](./docs/FORMAL_VERIFICATION_PLAN.md), and
[`CHANGELOG.md`](./CHANGELOG.md) for the next-phase status and remaining
hardware/data limitations.

Other reproducible entry points:

```sh
python -m benchmarks.benchmark_suite
python -m experiments.evidence_study
python -m experiments.distributed_quiescence_sim
python -m experiments.dense_topology_study
python -m experiments.real_data_study
python -m benchmarks.competitor_benchmark
python -m benchmarks.cognitive_fusion_benchmark
python -m src.pe_energy_estimator
```

## Hardware PPA Summary (FPGA & ASIC)

Synthesis and physical-design scripts export summaries under [`hardware/reports/`](./hardware/reports/).

| Flow / target | Area / Utilization | Max Frequency | Estimated Power | Report |
|---|---:|---:|---:|---|
| FPGA / Xilinx-7 | 1,757 LUTs / 1,578 FFs; 27 logic levels; 5.40 ns timing proxy | Not estimated | Not estimated | [`yosys_utilization.rpt`](./hardware/reports/yosys_utilization.rpt) |
| ASIC / sky130hd | Pending OpenROAD run (sky130hd) | Pending OpenROAD run (sky130hd) | Pending OpenROAD run (sky130hd) | [`openroad_ppa_summary.txt`](./hardware/reports/openroad_ppa_summary.txt) |

The four-node FPGA synthesis uses the deterministic **32-cycle iterative
restoring divider** for fixed-point credit splitting and reports 1,757 LUTs,
1,578 flip-flops, and a 27-level pre-LUT-map logic-depth proxy (5.40 ns at the
configured 0.20 ns/level assumption). These are copied from the
checked-in Yosys utilization report. Timing is a proxy, not placement or
routing static timing analysis; it does not establish timing closure. OpenROAD
results are tool estimates, not fabricated-silicon measurements. See
[`hardware/reports/README.md`](./hardware/reports/README.md) for units and
interpretation guidance.

RTL simulation requires Icarus Verilog; synthesis requires Yosys, and the ASIC
flow additionally requires OpenROAD-flow-scripts (or Docker):

```sh
iverilog -g2012 -s tb_qra_node_unit -o /tmp/qra_node_unit_tb hardware/qra_node_unit.sv hardware/tb_qra_node_unit.sv && vvp /tmp/qra_node_unit_tb
iverilog -g2012 -s tb_qra_threshold_gate -o /tmp/qra_threshold_gate_tb hardware/qra_threshold_gate.v hardware/tb_qra_threshold_gate.v && vvp /tmp/qra_threshold_gate_tb
iverilog -g2012 -s tb_acc_fpga_top -o /tmp/acc_fpga_top_tb hardware/qra_node_unit.sv hardware/fpga/acc_fpga_top.sv hardware/fpga/tb_acc_fpga_top.sv && vvp /tmp/acc_fpga_top_tb
yosys -p "read_verilog -sv hardware/qra_node_unit.sv; synth -top qra_node_unit; stat"
hardware/fpga/run_yosys_synth.sh
NODE_COUNT=8 hardware/fpga/run_yosys_synth.sh
hardware/openroad/run_openroad.sh
```

`hardware/fpga/acc_fpga.xdc` sets a 10 ns (100 MHz) clock and generic I/O timing budgets for Artix-7/Zynq-7000. Board-specific package pins and I/O standards must be supplied by the target board project. The synthesis script reports mapped LUT and flip-flop counts and Yosys combinational logic depth; its critical-path nanosecond value is only a configurable LUT-delay proxy (`LUT_DELAY_NS`, default 0.20 ns/level), not placement/routing static timing analysis.

The checked-in utilization report records **1,757 LUTs / 1,578 flip-flops**
with **27 pre-LUT-map logic levels** (about **5.40 ns proxy**) for the default
four-node array. FPGA deployment still requires device-specific
implementation/STA to establish actual timing closure.

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 3.3.0)*. Open-Source Research Proposal.

Project DOI: <https://doi.org/10.5281/zenodo.25765793>.
