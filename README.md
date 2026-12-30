# Artificial Cognitive Computer (ACC) — Version 2.1

**An Event-Driven, Context-Aware Cognitive Computing Architecture**  
**Author:** BOX | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

> **Status & Scope:** This repository hosts the unified Version 2.1 technical whitepaper, formal operational semantics, reproducible Python simulations (including paired statistical fault-detection studies and asynchronous actor-based distributed quiescence), and synthesizable SystemVerilog RTL modules verified with Icarus Verilog. It does not claim a fabricated silicon chip or calibrated hardware energy measurements.

---

## Core Documentation

* **[ACC_Whitepaper_V2_1_Unified.pdf](./ACC_Whitepaper_V2_1_Unified.pdf)** — **Primary Reference (V2.1):** Complete architectural specification, formal math, related work, paired statistical benchmarks, asynchronous quiescence results, analytical energy model, and RTL verification.
* **[ACC_Formal_Model_and_Math.md](./ACC_Formal_Model_and_Math.md)** — Markdown source for DCR 6-tuple semantics, adaptive thresholding, cycle prevention, and five-term energy equations.

---

## Architectural Overview

ACC organizes computation around four core dimensions supported by a cross-cutting **Shared Infrastructure**:

1. **DCR (Dynamic Cognitive Representation):** Models entities, properties, typed relations, states, events, and contexts with dual-time auditing ($t_{valid}$ vs. $t_{record}$) and epistemic conflict quarantine.
2. **CP (Cognitive Processing):** Enforces strict separation between *Inference*, independent *Evaluation*, *Decision*, and a policy-controlled *Execution Gate*.
3. **QRA (Quiescent Reactive Architecture):** Maintains nodes in a default low-activity quiescent state, waking localized neighborhoods only when events exceed adaptive relevance thresholds ($\Theta_i(t)$) while bypassing damping for safety-critical alerts ($U_k \ge U_{crit}$).
4. **PE (Physical Execution):** Research roadmap toward non-volatile, in-memory (ReRAM/MRAM), and asynchronous QDI hardware realizations, backed by synthesizable SystemVerilog RTL (`hardware/`).

---

## Reproducible Benchmark Highlights (V2.1)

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
* **RTL (`hardware/`):** The standalone Verilog threshold-gate baseline and the newer SystemVerilog QRA node unit (adaptive thresholding, 64-bit Epoch Bloom Filter, and Q16.16 credit splitting) are verified via Icarus Verilog (`iverilog`).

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

    # 7. Run RTL simulations (requires Icarus Verilog)
    iverilog -g2012 -s tb_qra_node_unit -o /tmp/qra_node_unit_tb hardware/qra_node_unit.sv hardware/tb_qra_node_unit.sv && vvp /tmp/qra_node_unit_tb
    iverilog -g2012 -s tb_qra_threshold_gate -o /tmp/qra_threshold_gate_tb hardware/qra_threshold_gate.v hardware/tb_qra_threshold_gate.v && vvp /tmp/qra_threshold_gate_tb

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 2.1.0)*. Open-Source Research Proposal.
