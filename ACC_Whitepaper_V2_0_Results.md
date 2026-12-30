# Artificial Cognitive Computer (ACC) — Whitepaper Addendum V2.0 (Revised)
**Software Simulation Results, Dense Topology Study & Illustrative Energy Model**
**Author:** BOX | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

---

## 1. Purpose of Addendum V2.0
This document reports reproducible software Proof-of-Concept (`PoC`) metrics and an illustrative analytical Physical Execution (`PE`) energy estimate, explicitly separating active switching energy from continuous quiescent retention power.

---

## 2. Software Logical Operation Benchmarks
The following are the exact operation counts and credit-check results printed by `python benchmark_suite.py` (10,000 nodes, seed 42). The baseline is a standard event-driven queue, not full-network periodic polling. The credit check runs centrally in the simulation; it is not distributed quiescence detection.

| Workload | ACC Ops | Std EDQ Ops | Saved vs EDQ | Central credit check |
| :--- | ---: | ---: | ---: | :--- |
| 1_Sparse (20) | 374 | 760 | 50.79% | 20/20 |
| 2_Noisy (500) | 500 | 19000 | 97.37% | 500/500 |
| 3_Bursty (300) | 5952 | 11400 | 47.79% | 300/300 |
| 4_Adversarial (50) | 150 | 1900 | 92.11% | 50/50 |

These are software operation counts, not hardware performance, energy measurements, or fault-detection recall.

---

## 3. Dense Topology & Activation Storm Containment
Evaluated on a coupled small-world graph (5,000 nodes, degree=25, `dense_topology_study.py`):
* **Fixed Attenuation QRA:** The moderate event propagates to **160 nodes (3.20%)** at the reported maximum depth of **2**.
* **Adaptive Damping QRA:** The moderate event activates **1 node (0.02%)**. The rare critical event activates **28 nodes total (0.56%)**, including its starting node, at the reported maximum depth of **1**.

---

## 4. Illustrative Physical Execution (PE) Energy Model
`pe_energy_estimator.py` prints the model estimates below for its assumed platforms and workloads. These are calculated from illustrative constants in the script, not calibrated device measurements or independently validated energy estimates. The ACC example uses 15 active operations and five active nodes; the periodic-scan comparison uses 20,000 operations and 10,000 active nodes.

| Platform | Periodic scan: total (active + idle), nJ | Event-driven: total (active + idle), nJ |
| :--- | :--- | :--- |
| Traditional CPU (CMOS + DRAM) | 23800.00 (13800.0 + 10000.0) | 10010.35 (10.35 + 10000.0) |
| Neuromorphic ASIC (SRAM-based) | 4400.00 (400.0 + 4000.0) | 4000.30 (0.3 + 4000.0) |
| Proposed ACC Target (ReRAM In-Memory) | 550.00 (50.0 + 500.0) | 500.04 (0.037 + 500.0) |

---

## 5. Hardware RTL Feasibility Note (`qra_threshold_gate`)
A preliminary RTL prototype (`qra_threshold_gate`) demonstrates edge threshold gating with the weights implemented in that module (`0.5*relevance + 0.3*urgency + 0.2*confidence`). It uses a synchronous clock (`clk`) and has not been synthesized or measured on hardware; it is a functional baseline only.
