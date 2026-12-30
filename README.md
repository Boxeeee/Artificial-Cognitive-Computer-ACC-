# Artificial Cognitive Computer (ACC) — Version 3.0

**An Event-Driven, Context-Aware Cognitive Computing Architecture**  
**Author:** BOX | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

> **Status & Scope:** This repository hosts the unified Version 3.0 technical whitepaper, formal operational semantics, reproducible Python simulations (including paired statistical fault-detection studies and asynchronous actor-based distributed quiescence), and synthesizable SystemVerilog RTL modules verified with Icarus Verilog and Yosys. It does not claim a fabricated silicon chip or calibrated hardware energy measurements.

---

## Core Documentation

* **[ACC_Whitepaper_V3_0_Final.pdf](./ACC_Whitepaper_V3_0_Final.pdf)** — **Primary Reference (Version 3.0):** Complete architectural specification, formal math, related work, paired statistical benchmarks, asynchronous quiescence results, analytical energy model, and RTL verification.
* **[ACC_Formal_Model_and_Math.md](./ACC_Formal_Model_and_Math.md)** — Markdown source for DCR 6-tuple semantics, adaptive thresholding, cycle prevention, and five-term energy equations.

---

## Architectural Overview

ACC organizes computation around four core dimensions supported by a cross-cutting **Shared Infrastructure**:

1. **DCR (Dynamic Cognitive Representation):** Models entities, properties, typed relations, states, events, and contexts with dual-time auditing ($t_{valid}$ vs. $t_{record}$) and epistemic conflict quarantine.
2. **CP (Cognitive Processing):** Enforces strict separation between *Inference*, independent *Evaluation*, *Decision*, and a policy-controlled *Execution Gate*.
3. **QRA (Quiescent Reactive Architecture):** Maintains nodes in a default low-activity quiescent state, waking localized neighborhoods only when events exceed adaptive relevance thresholds ($\Theta_i(t)$) while bypassing damping for safety-critical alerts ($U_k \ge U_{crit}$).
4. **PE (Physical Execution):** Research roadmap toward non-volatile, in-memory (ReRAM/MRAM), and asynchronous QDI hardware realizations, backed by synthesizable SystemVerilog RTL (`hardware/`).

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
* **GALS SystemVerilog RTL & Yosys Gate-Level Synthesis (`hardware/qra_node_unit.sv`):** Synthesizes to **7,780 logic cells**, **92 flip-flops**, and **0 memory blocks**. The node uses four-phase `req/ack` handshaking and idle clock gating; RTL behavior is verified with Icarus Verilog.

### 5. FD001-Shaped Turbofan Telemetry vs. LIF-SNN Benchmark (`nasa_cmapss_benchmark.py`)

Results on the deterministic FD001-shaped fallback dataset with **216 injected sensor glitches/spoofs**:

| Architecture | F1-Score | FPR under 216 glitches | Operation reduction vs. Std EDQ | Operation reduction vs. LIF-SNN |
| :--- | ---: | ---: | ---: | ---: |
| Std EDQ | 57.63% | 52.31% | 0.00% | — |
| LIF-SNN | 57.77% | 11.57% | — | 0.00% |
| **Proposed ACC (DCR + QRA + CP)** | **91.41%** | **0.00%** | **25.36%** | **76.38%** |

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

    # 7. Run the FD001-shaped turbofan telemetry benchmark
    python nasa_cmapss_benchmark.py

    # 8. Run RTL simulations (requires Icarus Verilog)
    iverilog -g2012 -s tb_qra_node_unit -o /tmp/qra_node_unit_tb hardware/qra_node_unit.sv hardware/tb_qra_node_unit.sv && vvp /tmp/qra_node_unit_tb
    iverilog -g2012 -s tb_qra_threshold_gate -o /tmp/qra_threshold_gate_tb hardware/qra_threshold_gate.v hardware/tb_qra_threshold_gate.v && vvp /tmp/qra_threshold_gate_tb

    # 9. Synthesize the GALS QRA node unit (requires Yosys)
    yosys -p "read_verilog -sv hardware/qra_node_unit.sv; synth -top qra_node_unit; stat"

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 3.0.0)*. Open-Source Research Proposal.
