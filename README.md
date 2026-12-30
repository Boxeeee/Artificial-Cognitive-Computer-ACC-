# Artificial Cognitive Computer (ACC) — Version 3.1

**An Event-Driven, Context-Aware Cognitive Computing Architecture**  
**Author:** BOX | **ORCID:** https://orcid.org/0009-0004-8118-3626 | **Contact:** Boxeee@proton.me
**License:** Documentation is CC BY 4.0; `.py`, `.sv`, and `.v` source files are Apache-2.0.

> **Status & Scope:** This repository hosts the unified Version 3.1 technical whitepaper, formal operational semantics, reproducible Python simulations (including paired statistical fault-detection studies and asynchronous actor-based distributed quiescence), and synthesizable SystemVerilog RTL modules verified with Icarus Verilog and Yosys. It does not claim a fabricated silicon chip or calibrated hardware energy measurements.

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

* **[ACC_Whitepaper_V3_1_Final.pdf](./ACC_Whitepaper_V3_1_Final.pdf)** — **Primary Reference (Version 3.1):** Complete architectural specification, formal math, related work, paired statistical benchmarks, asynchronous quiescence results, analytical energy model, and RTL verification.
* **[ACC_Formal_Model_and_Math.md](./ACC_Formal_Model_and_Math.md)** — Markdown source for DCR 6-tuple semantics, adaptive thresholding, cycle prevention, and five-term energy equations.

---

## Architectural Overview

ACC organizes computation around four core dimensions supported by a cross-cutting **Shared Infrastructure**:

1. **DCR (Dynamic Cognitive Representation):** Models entities, properties, typed relations, states, events, and contexts with dual-time auditing ($t_{valid}$ vs. $t_{record}$) and epistemic conflict quarantine.
2. **CP (Cognitive Processing):** Enforces strict separation between *Inference*, independent *Evaluation*, *Decision*, and a policy-controlled *Execution Gate*.
3. **QRA (Quiescent Reactive Architecture):** Maintains nodes in a default low-activity quiescent state, waking localized neighborhoods only when events exceed adaptive relevance thresholds ($\Theta_i(t)$) while bypassing damping for safety-critical alerts ($U_k \ge U_{crit}$).
4. **PE (Physical Execution):** A time-multiplexed physical GALS processing element (PE) accepts a `node_id` context and serves up to $M = 2^{NODE\_ID\_WIDTH}$ virtual nodes (1,024 at the default width of 10). Node-local persistent state is held in an external/tile ReRAM, MRAM, or SRAM; the PE returns `node_id_out` with forwarded work so the tile can select that state. Sharing one PE amortizes its logic area and static leakage across those virtual nodes, at the cost of serializing their service.

---

## Reproducible Benchmark Highlights (Version 3.0)

### 1. Logical Operation Savings (`benchmark_suite.py`, 10,000 nodes vs. Std EDQ)

| Workload Pattern | Injected Events | ACC Logical Ops | Std EDQ Ops | Operation Reduction |
| :--- | ---: | ---: | ---: | ---: |
| **1. Sparse** | 20 | 374 | 760 | **50.79%** |
| **2. Noisy** | 500 | 500 | 19,000 | **97.37%** |
| **3. Bursty** | 300 | 5,952 | 11,400 | **47.79%** |
| **4. Adversarial** | 50 | 150 | 1,900 | **92.11%** |

### 2. Paired Multi-Sensor Fault Detection (`evidence_study.py`)
* **Single Snapshot:** ACC Cluster achieves **F1 = 0.798** (Precision = 0.668, Recall = 1.000), outperforming Two-Path (0.759) and Local Threshold (0.619).
* **5-Snapshot (2-of-3 Persistence Filter):** ACC Cluster achieves **F1 = 0.957** (Precision = 0.921, Recall = 1.000), with paired 95% confidence interval gains of **+0.012 to +0.027** over Two-Path.

### 3. Asynchronous Distributed Quiescence (`distributed_quiescence_sim.py`)
* **1,000 Cyclic Nodes / 2,003 Messages:** Verified exact credit conservation (`1.0`), empty queues across all actors, **0 deadlocks/livelocks**, and **0.0188 ms** mean message latency.

### 4. Dense Topology & Hardware RTL Verification
* **Small-World Containment (`dense_topology_study.py`, 5,000 nodes, $k=25$):** Adaptive damping limits moderate events to **1 node (0.02%)** while critical alerts wake **28 nodes (0.56%)**.
* **GALS SystemVerilog RTL & Yosys Gate-Level Synthesis (`hardware/qra_node_unit.sv`):** The time-multiplexed PE carries a 10-bit virtual-node context, scopes its active epoch Bloom filter to that context, uses four-phase `req/ack` handshaking, and disables its clock while quiescent. Current Yosys generic synthesis reports **7,836 cells**, including **112 flip-flops** and **0 memory blocks**, for one physical PE. Dividing by $M=1{,}024$ gives **7.65 generic cells per virtual node** (including 0.11 PE flip-flops per node); this simple area amortization assumes node-local persistent state resides in external/tile memory, not duplicated in the PE.
* **Hardware Verification & Physical Flow:** Icarus verifies node-context switching and GALS behavior; Yosys reports generic synthesis cells and flip-flops. `hardware/openroad/run_openroad.sh` runs the OpenROAD-flow-scripts `sky130hd` flow at a 10 ns target period and prints post-route area, WNS, estimated maximum frequency, and power when metrics are available. These are flow estimates, not fabricated-silicon measurements.

### 5. FD001 Telemetry Anomaly-Detection Benchmark (`nasa_cmapss_benchmark.py`)

Results on the deterministic synthetic FD001-shaped dataset with **216 injected sensor noise bursts**:

| Architecture | Precision | Recall | F1-Score | FPR on injected bursts | Ops saved vs. Std EDQ | Ops saved vs. LIF-SNN | Ops saved vs. EWMA |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Std EDQ | 40.48% | 100.00% | 57.63% | 52.31% | 0.00% | -216.05% | -14.01% |
| LIF-SNN | 41.05% | 97.45% | 57.77% | 11.57% | -216.05% | 0.00% | -260.34% |
| Multivariate EWMA | 79.91% | 90.86% | 85.03% | 26.39% | 12.29% | 72.25% | 0.00% |
| **Proposed ACC (DCR + QRA + CP)** | **86.19%** | **97.31%** | **91.41%** | **0.00%** | **25.36%** | **76.38%** | **14.90%** |

Negative operation savings indicate that the architecture uses more operations than the comparison baseline. Use `--data-dir` for local raw `train_FD001.txt` (and optional `test_FD001.txt` plus `RUL_FD001.txt`) or `--download` to fetch/cache the official data; no option selects the deterministic synthetic fallback.

---

## Quick Start & Running Simulations

    # 1. Run unit and invariant tests
    python test_acc.py

    # 2. Run 10,000-node workload benchmark suite
    python benchmark_suite.py

    # 3. Run paired fault-detection & stress tests
    python evidence_study.py

    # 4. Run asynchronous distributed quiescence simulation
    python distributed_quiescence_sim.py

    # 5. Run dense small-world activation storm study
    python dense_topology_study.py

    # 6. Compute five-term physical energy bounds
    python pe_energy_estimator.py

    # 7. Run deterministic synthetic data; use --data-dir or --download for real NASA FD001
    python nasa_cmapss_benchmark.py
    python nasa_cmapss_benchmark.py --data-dir /path/to/CMAPSSData
    python nasa_cmapss_benchmark.py --download

    # 8. Run RTL simulations (requires Icarus Verilog)
    iverilog -g2012 -s tb_qra_node_unit -o /tmp/qra_node_unit_tb hardware/qra_node_unit.sv hardware/tb_qra_node_unit.sv && vvp /tmp/qra_node_unit_tb
    iverilog -g2012 -s tb_qra_threshold_gate -o /tmp/qra_threshold_gate_tb hardware/qra_threshold_gate.v hardware/tb_qra_threshold_gate.v && vvp /tmp/qra_threshold_gate_tb

    # 9. Synthesize the GALS QRA node unit (requires Yosys)
    yosys -p "read_verilog -sv hardware/qra_node_unit.sv; synth -top qra_node_unit; stat"

    # 10. Run the optional SkyWater 130nm physical-design flow
    hardware/openroad/run_openroad.sh

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 3.1.0)*. Open-Source Research Proposal.
