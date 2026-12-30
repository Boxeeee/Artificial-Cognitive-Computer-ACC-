# Artificial Cognitive Computer (ACC) — Version 2.0

**An Event-Driven, Context-Aware Cognitive Computing Architecture**  
**Author:** BOX | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

> **Status & Scope:** This repository hosts the unified Version 2.0 technical whitepaper, formal operational semantics, and reproducible Python Proof-of-Concept (PoC) simulations. It does not claim a fabricated silicon chip or calibrated hardware energy measurements.

---

## Core Documentation

* **[ACC_Whitepaper_V2_0_Unified.pdf](./ACC_Whitepaper_V2_0_Unified.pdf)** — **Primary Reference (V2.0):** Complete architectural specification, formal math, related work, empirical results, and analytical energy model.
* **[ACC_Formal_Model_and_Math.md](./ACC_Formal_Model_and_Math.md)** — Markdown source for DCR 6-tuple semantics, adaptive thresholding, cycle prevention, and five-term energy equations.
* **[ACC_Whitepaper_V2_0_Results.md](./ACC_Whitepaper_V2_0_Results.md)** — Detailed software simulation logs, small-world topology containment metrics, and RTL feasibility notes.

---

## Architectural Overview

ACC organizes computation around four core dimensions supported by a cross-cutting **Shared Infrastructure**:

1. **DCR (Dynamic Cognitive Representation):** Models entities, properties, typed relations, states, events, and contexts with dual-time auditing ($t_{valid}$ vs. $t_{record}$) and epistemic conflict quarantine.
2. **CP (Cognitive Processing):** Enforces strict separation between *Inference*, independent *Evaluation*, *Decision*, and a policy-controlled *Execution Gate*.
3. **QRA (Quiescent Reactive Architecture):** Maintains nodes in a default low-activity quiescent state, waking localized neighborhoods only when events exceed adaptive relevance thresholds ($\Theta_i(t)$) while bypassing damping for safety-critical alerts ($U_k \ge U_{crit}$).
4. **PE (Physical Execution):** Research roadmap toward non-volatile, in-memory (ReRAM/MRAM), and asynchronous QDI hardware realizations.

---

## Reproducible Benchmark Highlights (V2.0)

Evaluated on a 10,000-node graph (`benchmark_suite.py`, seed 42) against a **Standard Event-Driven Queue (Std EDQ)** baseline:

| Workload Pattern | Injected Events | ACC Logical Ops | Std EDQ Ops | Operation Reduction | Central Credit Check |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **1. Sparse** | 20 | 374 | 760 | **50.79%** | 20 / 20 (Pass) |
| **2. Noisy** | 500 | 500 | 19,000 | **97.37%** | 500 / 500 (Pass) |
| **3. Bursty** | 300 | 5,952 | 11,400 | **47.79%** | 300 / 300 (Pass) |
| **4. Adversarial** | 50 | 150 | 1,900 | **92.11%** | 50 / 50 (Pass) |

* **Dense Topology Containment (`dense_topology_study.py`):** On a 5,000-node small-world graph ($k=25$), adaptive damping restricts moderate events to **1 node (0.02%)** while allowing critical emergency alerts to activate **28 nodes (0.56%)**.

---

## Quick Start & Running Simulations

No external heavy dependencies are required beyond standard Python 3.9+.

    # 1. Run unit and invariant tests
    python test_acc.py

    # 2. Run the 10,000-node workload benchmark suite against Std EDQ
    python benchmark_suite.py

    # 3. Run the dense small-world activation storm study
    python dense_topology_study.py

    # 4. Run the industrial motor dual-sensor walkthrough
    python motor_example.py

    # 5. Compute illustrative five-term physical energy bounds
    python pe_energy_estimator.py

---

## Citation

If you reference this work, please use the metadata in [`CITATION.cff`](./CITATION.cff) or cite:

> BOX. (2026). *Artificial Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive Computing Architecture (Version 2.0.0)*. Open-Source Research Proposal.
