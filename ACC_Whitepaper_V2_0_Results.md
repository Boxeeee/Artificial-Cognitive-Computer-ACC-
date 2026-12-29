# Artificial Cognitive Computer (ACC) — Whitepaper Addendum V2.0 (Revised)
**Experimental Validation, Dense Topology Containment & Calibrated Energy Analysis**  
**Author:** BOX | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

---

## 1. Purpose of Addendum V2.0
This document reports reproducible software Proof-of-Concept (`PoC`) metrics and a calibrated analytical Physical Execution (`PE`) energy breakdown, explicitly separating active switching energy from continuous quiescent retention power.

---

## 2. Software Logical Operation Benchmarks (10,000-Node Network, Seed=42)
Evaluated across four workload regimes against a full-network periodic-scan baseline (`benchmark_suite.py`):
* **Sparse Events (20 alerts):** 300 ACC logical ops vs. 400,000 baseline ops (**99.92% logical op reduction**, 0.05% avg. active nodes).
* **Noisy Stream (500 sub-threshold readings):** 500 edge-filter ops vs. 10,000,000 baseline ops (**99.995% logical op reduction**, 0.00% cognitive wake-ups).
* **Bursty Traffic (300 simultaneous spikes):** 4,430 logical ops vs. 6,000,000 baseline ops (**99.93% logical op reduction**, 0.049% avg. active nodes).
* **Adversarial & Late-Arriving Events (50 spoofed/out-of-order inputs):** 150 logical ops vs. 1,000,000 baseline ops (**99.98% logical op reduction**).

*(Note: Logical operation savings measure algorithmic pruning relative to full-network polling and do not translate linearly to electrical energy savings due to static retention power.)*

---

## 3. Dense Topology & Activation Storm Containment
Evaluated on a coupled small-world graph (5,000 nodes, degree=25, `dense_topology_study.py`):
* **Fixed Attenuation QRA:** A moderate anomaly (Score = 0.845) propagates to **160 nodes (3.20%)** across depth 2.
* **Adaptive Damping QRA:** Congestion-aware thresholding + stronger damping contains moderate events to **1 node (0.02%)**, while relaxing damping for life/safety-critical alerts (`Urgency = 0.99`) to allow controlled propagation across **28 neighboring nodes (0.56%)**.

---

## 4. Calibrated Physical Execution (PE) Energy Breakdown
Using `pe_energy_estimator.py` across 10,000 nodes over a 10 ms window, explicitly accounting for continuous static idle retention ($10,000 \text{ nodes} \times P_{\text{idle}} \times 0.01\text{ s}$):

| Hardware Platform | Periodic Scan (20k Ops) | ACC Selective (15 Ops) | Active Energy Saved | Total Energy Ratio (Incl. Static Idle) |
| :--- | :---: | :---: | :---: | :---: |
| **1. CMOS CPU + DRAM** ($P_{\text{idle}} = 100\text{ nW/node}$) | 23,800.00 nJ (13,800 Active + 10,000 Idle) | **10,010.35 nJ** (10.35 Active + 10,000 Idle) | **99.92%** | **2.38x** |
| **2. Neuromorphic SRAM** ($P_{\text{idle}} = 40\text{ nW/node}$) | 4,400.00 nJ (400 Active + 4,000 Idle) | **4,000.30 nJ** (0.30 Active + 4,000 Idle) | **99.92%** | **1.10x** |
| **3. Proposed ReRAM Target** ($P_{\text{idle}} = 5\text{ nW/node}$) | 550.00 nJ (50 Active + 500 Idle) | **500.04 nJ** (0.04 Active + 500 Idle) | **99.92%** | **1.10x** |

### Key Physical Insight (The Static Retention Bottleneck)
While selective activation reduces **active dynamic switching energy by >99.9%**, total system energy over quiet windows is dominated by static state-retention power ($500\text{ nJ}$ in ReRAM; $10,000\text{ nJ}$ in CMOS). Therefore, physical ACC hardware research must prioritize **zero-standby non-volatile state retention (e.g., power-gated MRAM/ReRAM)** rather than dynamic compute reduction alone.

---

## 5. Hardware RTL Feasibility Note (`qra_threshold_gate`)
A preliminary synthesizable RTL prototype (`qra_threshold_gate`) demonstrates edge threshold gating using bit-shift arithmetic (`0.5*relevance + 0.25*urgency + 0.25*confidence`). Note that this initial prototype uses a synchronous clock (`clk`) for FPGA verification and serves only as a functional baseline prior to asynchronous handshake design.
