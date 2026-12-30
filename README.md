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

## Reproducible Benchmark Highlights (Version 3.0)

### 1. Logical Operation Savings (`benchmarks/benchmark_suite.py`, 10,000 nodes vs. Std EDQ)

| Workload Pattern | Injected Events | ACC Logical Ops | Std EDQ Ops | Operation Reduction |
| :--- | ---: | ---: | ---: | ---: |
| **1. Sparse** | 20 | 374 | 760 | **50.79%** |
| **2. Noisy** | 500 | 500 | 19,000 | **97.37%** |
| **3. Bursty** | 300 | 5,952 | 11,400 | **47.79%** |
| **4. Adversarial** | 50 | 150 | 1,900 | **92.11%** |

### 2. Paired Multi-Sensor Fault Detection (`experiments/evidence_study.py`)
* **Single Snapshot:** ACC Cluster achieves **F1 = 0.798** (Precision = 0.668, Recall = 1.000), outperforming Two-Path (0.759) and Local Threshold (0.619).
* **5-Snapshot (2-of-3 Persistence Filter):** ACC Cluster achieves **F1 = 0.957** (Precision = 0.921, Recall = 1.000), with paired 95% confidence interval gains of **+0.012 to +0.027** over Two-Path.

### 3. Asynchronous Distributed Quiescence (`experiments/distributed_quiescence_sim.py`)
* **1,000 Cyclic Nodes / 2,003 Messages:** Verified exact credit conservation (`1.0`), empty queues across all actors, **0 deadlocks/livelocks**, and **0.0188 ms** mean message latency.

### 4. Dense Topology & Hardware RTL Verification
* **Small-World Containment (`experiments/dense_topology_study.py`, 5,000 nodes, $k=25$):** Adaptive damping limits moderate events to **1 node (0.02%)** while critical alerts wake **28 nodes (0.56%)**.
* **Hierarchical Routing (5,000-node mesh, 512-packet burst):** The deterministic routing model compares adaptive flat XY/YX routes with an 8×8 cluster mesh and four independently arbitrated lanes. Flat routing measured **15.40 mean / 114 worst-case hops**, **4.10%** link collisions, and peak lane load 3. Hierarchical routing measured **7.21 mean / 23 worst-case hops**, **0.16%** collisions, and peak lane load 2; its conservative configured bound is **44 hops**. Collision improvements assume four lanes and load-aware route selection, so they are not a like-for-like single-wire comparison. Run `python -m experiments.dense_topology_study --nodes 5000 --events 128 --fanout 4`; the study requires at least 1,000 nodes.
* **GALS SystemVerilog RTL & Yosys Gate-Level Synthesis (`hardware/qra_node_unit.sv`):** The time-multiplexed PE carries a 10-bit virtual-node context, scopes its active epoch Bloom filter to that context, uses four-phase `req/ack` handshaking, and disables its clock while quiescent. The separately reported Yosys generic synthesis of one physical PE is **7,836 cells**, including **112 flip-flops** and **0 memory blocks**. Dividing by $M=1{,}024$ gives **7.65 generic cells per virtual node** (including 0.11 PE flip-flops per node); this simple area amortization assumes node-local persistent state resides in external/tile memory, not duplicated in the PE. The FPGA PPA summary below is a different, four-node LUT-mapped array flow.
* **Hardware Verification & Physical Flow:** Icarus verifies node-context switching and GALS behavior; Yosys reports generic synthesis cells and flip-flops. `hardware/openroad/run_openroad.sh` runs the OpenROAD-flow-scripts `sky130hd` flow at a 10 ns target period and prints post-route area, WNS, estimated maximum frequency, and power when metrics are available. These are flow estimates, not fabricated-silicon measurements.

### 5. Illustrative Competitor Comparison (`benchmarks/competitor_benchmark.py`)

The reproducible model compares a periodic ARM Cortex-M4 MCU and event-triggered accelerator with Loihi-class and TrueNorth-class spiking neural network (SNN) models and the ACC event tile. It explicitly reports modeled energy per cognitive/synaptic event (pJ/event) and event latency for a sparse 1,000-event/s telemetry workload. The CPU/MCU latency includes the modeled 1 ms polling interval; event-driven latency includes wake-up and per-event service time.

Run `python -m benchmarks.competitor_benchmark` to print the technology-normalized comparison. These architecture-level inputs and outputs are illustrative assumptions, not measured competitor silicon results; queueing, memory, sensor I/O, and shared-system costs are excluded.

### 6. Multimodal Cognitive Fusion (`benchmarks/cognitive_fusion_benchmark.py`)
* On **2,000 deterministic synthetic samples** with noisy 12-bin acoustic and vibration streams (Gaussian σ=0.9), an event threshold followed by temporal nearest-template fusion reached **83.9% acoustic-only**, **83.2% vibration-only**, and **92.4% fused** accuracy. This software pattern-recognition task requires no hardware redesign and is a synthetic benchmark, not a real sensor dataset.

### 7. FD001 Telemetry Anomaly-Detection Benchmark (`benchmarks/nasa_cmapss_benchmark.py`)

Results on the deterministic synthetic FD001-shaped dataset with **216 injected sensor noise bursts**:

| Architecture | Precision | Recall | F1-Score | FPR on injected bursts | Ops saved vs. Std EDQ | Ops saved vs. LIF-SNN | Ops saved vs. EWMA |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Std EDQ | 40.48% | 100.00% | 57.63% | 52.31% | 0.00% | -216.05% | -14.01% |
| LIF-SNN | 41.05% | 97.45% | 57.77% | 11.57% | -216.05% | 0.00% | -260.34% |
| Multivariate EWMA | 79.91% | 90.86% | 85.03% | 26.39% | 12.29% | 72.25% | 0.00% |
| **Proposed ACC (DCR + QRA + CP)** | **86.19%** | **97.31%** | **91.41%** | **0.00%** | **25.36%** | **76.38%** | **14.90%** |

Negative operation savings indicate that the architecture uses more operations than the comparison baseline. Use `--data-dir` for local raw `train_FD001.txt` (and optional `test_FD001.txt` plus `RUL_FD001.txt`) or `--download` to fetch/cache the official data; no option selects the deterministic synthetic fallback.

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

Other reproducible entry points:

```sh
python -m benchmarks.benchmark_suite
python -m experiments.evidence_study
python -m experiments.distributed_quiescence_sim
python -m experiments.dense_topology_study
python -m benchmarks.competitor_benchmark
python -m benchmarks.cognitive_fusion_benchmark
python -m src.pe_energy_estimator
```

## Hardware PPA Summary (FPGA & ASIC)

Synthesis and physical-design scripts export summaries under [`hardware/reports/`](./hardware/reports/).

| Flow / target | Area / Utilization | Max Frequency | Estimated Power | Report |
|---|---:|---:|---:|---|
| FPGA / Xilinx-7 | 1,757 LUTs / 1,578 FFs; 27 logic levels; 5.40 ns proxy | 185.19 MHz (proxy) | Not estimated | [`yosys_utilization.rpt`](./hardware/reports/yosys_utilization.rpt) |
| ASIC / sky130hd | Pending OpenROAD run (sky130hd) | Pending OpenROAD run (sky130hd) | Pending OpenROAD run (sky130hd) | [`openroad_ppa_summary.txt`](./hardware/reports/openroad_ppa_summary.txt) |

The four-node FPGA synthesis uses the deterministic **32-cycle iterative
restoring divider** for fixed-point credit splitting and reports 1,757 LUTs,
1,578 flip-flops, and a 27-level pre-LUT-map logic-depth proxy (about 5.40 ns,
or 185.19 MHz at the configured 0.20 ns/level assumption). The proxy is within
the 10 ns / 100 MHz target; it is not placement or routing static timing
analysis, so device implementation/STA is still required to establish actual
timing closure. OpenROAD results are tool estimates, not fabricated-silicon
measurements. See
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

With Yosys 0.33, the optimized default four-node array maps to **1,757 LUTs / 1,578 flip-flops** with **27 pre-LUT-map logic levels** (about **5.40 ns / 185.19 MHz proxy**) using the **32-cycle iterative restoring divider**. The logic-depth proxy is within the 10 ns target; FPGA deployment still requires device-specific implementation/STA to establish actual timing closure.

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 3.3.0)*. Open-Source Research Proposal.
