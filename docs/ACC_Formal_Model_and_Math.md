# Artificial Cognitive Computer (ACC) — Formal Mathematical Model & Operational Semantics
**Addressing Peer-Review Critiques on Formalism, Distributed Quiescence, Cycle Prevention & Five-Term Energy Accounting**  
**Document version:** V3.3.0 | **Date:** December 2026
**Author:** BOX (ORCID: 0009-0004-8118-3626) | **Contact:** Boxeee@proton.me | **License:** CC BY 4.0

The equations below describe proposed target semantics. They are not all implemented by the software proof of concept; in particular, its credit accounting is centralized.

---

## 1. Formal Mathematical Definition of DCR
A Dynamic Cognitive Representation state at recording time $t_r$ is defined as a 6-tuple:
$$\mathcal{D}(t_r) = \langle \mathcal{E}, \mathcal{P}, \mathcal{R}, \mathcal{S}, \mathcal{V}, \mathcal{C} \rangle$$

where:
* $\mathcal{E}$ is the set of identifiable entities $e_i$.
* $\mathcal{P}: \mathcal{E} \times \mathbb{T}_{valid} \times \mathbb{T}_{record} \rightarrow \mathbb{V} \times [0,1] \times \Sigma$ maps an entity at dual-time $(t_v, t_r)$ to a value $v$, confidence score $c \in [0,1]$, and provenance source $\sigma \in \Sigma$.
* $\mathcal{R} \subseteq \mathcal{E} \times \mathcal{E} \times \Lambda \times [0,1]$ represents directed, typed relations ($\lambda \in \Lambda$) with semantic coupling weight $w_{ij} \in [0,1]$.

### Epistemic Conflict & Dual-Time Resolution Rule
Given an incoming observation $o_{new} = (e_i, v_{new}, t_v, t_r, c_{new}, \sigma_{new})$ and the chronologically preceding valid state $v_{prev}$ at $t'_{v} \le t_v$:
$$\text{Conflict}(o_{new}) = \mathbb{I}\Big( |v_{new} - v_{prev}| > \Delta_{max}(e_i) \;\land\; c_{new} < \theta_{trust} \Big)$$
* All observations are appended to an immutable append-only log ordered by valid occurrence time $t_v$ (preventing silent overwrites).
* If $\text{Conflict}(o_{new}) = 1$, the observation is quarantined as an unverified hypothesis and **blocked from updating active state $S(e_i)$**.

---

## 2. Proposed QRA Semantics, Cycle Prevention & Quiescence
The target QRA design uses the following rules. The software proof of concept currently simulates propagation centrally and does not establish distributed termination without polling.

### A. Activation & Adaptive Threshold Equation
For an event $k$ arriving at node $i$ with signal strength $\Phi_k \in [0,1]$:
$$\text{Wake}(i, k) \iff \Phi_k \ge \Theta_i(t), \quad \text{where } \Theta_i(t) = \Theta_{base} + \alpha \cdot \rho_{local}(t) \cdot \mathbb{I}(U_k < U_{crit})$$
* $\rho_{local}(t)$ is the local active-node congestion ratio.
* $\alpha$ is the damping gain, automatically bypassed when event urgency $U_k \ge U_{crit}$ (preserving rare life/safety-critical alerts).

### B. Cycle Prevention & Bounded Attenuation
In cyclic graphs, propagation along edge $(i \to j)$ decays multiplicatively:
$$\Phi^{(d+1)}_j = \Phi^{(d)}_i \cdot \gamma \cdot w_{ij}, \quad \gamma \in (0, 1)$$
Combined with per-event epoch tokens $\tau_k$ (Visited Set / Bloom Filter at hardware level), any cycle $(i \to \dots \to i)$ is strictly suppressed because $\Phi^{(d+L)}_i < \Phi^{(d)}_i$ and duplicate epoch tokens $\tau_k$ are dropped in $O(1)$ time.

### C. Distributed Quiescence Detection (Credit-Recovery Protocol)
An empty local event queue does **not** imply global quiescence in distributed execution. A distributed implementation would need a termination-detection protocol. The current benchmark instead maintains event credits in one central process and checks that returned credit sums to the initial credit; this is a centralized accounting check, not an implementation of Dijkstra-Scholten:
* An initiating root event injects total credit $C_{total} = 1.0$.
* Whenever an active node $i$ spawns $m$ neighbor activations, it splits its remaining credit $C_i$ equally among the $m$ messages ($C_{child} = C_i / m$).
* The RTL implements fixed-point credit splitting with a deterministic **32-cycle iterative restoring divider**. Credit forwarding waits for the division to complete; the quotient and remainder are then distributed exactly across the selected neighbors, preserving the total credit without a combinational divider on the critical path.
* In the proposed protocol, a node finishing local evaluation with no further messages returns its held credit $C_i$ to the root accumulator.
* **Target Global Quiescence Invariant:** In a correct distributed protocol, quiescence requires:
  $$\sum_{j \in \text{Returned}} C_j = C_{total} \quad \land \quad \forall i \in \mathcal{E}, \; \text{Queue}_i = \emptyset$$

---

## 3. Architectural Novelty: Why ACC Differs from Prior Systems

| Capability / Dimension | Standard Event-Driven / Dataflow | Neuromorphic (SNN) | Temporal Knowledge Graphs | **ACC (DCR + CP + QRA)** |
| :--- | :--- | :--- | :--- | :--- |
| **Activation Trigger** | Raw message arrival | Membrane potential spike | External query / batch ETL | **Semantic relevance + confidence + congestion threshold** |
| **Knowledge State** | Stateless / transient buffers | Implicit synaptic weights | Static schema, heavy query cost | **Explicit provenance, dual-time & conflict quarantine** |
| **Decision Safety** | Direct execution on trigger | Spike-driven motor output | Passive storage only | **Mandatory separation of Inference, Evaluation & Policy Gate** |

---

## 4. Complete Five-Term Physical Energy Accounting (PE)
Per peer-review requirements, total energy over window $T$ across $N$ nodes is modeled as:
$$E_{\text{total}} = E_{\text{compute}} + E_{\text{memory}} + E_{\text{communication}} + E_{\text{idle}} + E_{\text{control}}$$

Where (these are model assumptions, not calibrated device measurements):
* $E_{\text{compute}} = N_{ops} \cdot e_{alu}$ (Active cognitive evaluation operations).
* $E_{\text{memory}} = N_{read} \cdot e_{rd} + N_{write} \cdot e_{wr}$ (In-memory ReRAM vs. off-chip DRAM).
* $E_{\text{communication}} = N_{hops} \cdot (e_{link} + e_{router})$ (On-chip event routing energy across propagation depth $d$).
* $E_{\text{idle}} = N \cdot P_{retention} \cdot T$ (Continuous static state-retention power across all quiescent nodes).
* $E_{\text{control}} = N_{events} \cdot e_{gate} + N_{active} \cdot e_{credit}$ (Hardware threshold comparator + credit-based quiescence tracking overhead).

## 5. Time-Multiplexed Physical Execution (PE) Mapping

`hardware/qra_node_unit.sv` describes one physical, clock-gated GALS PE, not one instantiated RTL core per graph node. Its `NODE_ID_WIDTH` parameter defaults to 10, allowing the tile scheduler to select among $M = 2^{10} = 1{,}024$ virtual node contexts using `node_id`; `node_id_out` tags forwarded work for the selected context. A larger graph can be divided among multiple PE/tile pairs. The PE's active 64-bit epoch Bloom filter hashes event tokens with the folded node ID and resets its active filter when either the node context or event epoch changes, preventing one selected context's bits from being treated as another's history.

Persistent per-node state belongs in tile-local ReRAM/MRAM/SRAM and is selected by the context ID. The current RTL demonstrates context selection and context-isolated active Bloom-filter behavior; it does not implement a backing-memory interface or save/restore snapshots of the Bloom filter. That storage/controller is an integration boundary, not part of the synthesized PE count. With the updated context logic, Yosys generic synthesis reports 7,836 cells, including 112 flip-flops and no memory blocks, for one PE. Separately, the optimized four-node FPGA array (`hardware/fpga/acc_fpga_top.sv`) using the 32-cycle iterative restoring divider reports **1,757 LUTs, 1,578 flip-flops, and 27 pre-LUT-map logic levels**, a **~5.40 ns / 185.19 MHz timing proxy** against the 100 MHz target. This is a synthesis proxy, not placement-and-routing static timing analysis. A simple area amortization is:
$$A_{\text{virtual node}} = \frac{A_{\text{physical PE}}}{M}$$
which is 7.65 generic cells per virtual node at $M=1{,}024$; the PE flip-flop contribution is 0.11 per virtual node. The same first-order division applies to the PE's static leakage contribution, with memory, tile control, and scheduling overhead accounted separately. Amortization does not imply 1,024-way simultaneous execution: virtual nodes share PE service time.

The RTL testbench switches between distinct `node_id` values while exercising the four-phase `req/ack` handshake and quiescent clock gating. `hardware/openroad/` supplies an optional OpenROAD-flow-scripts configuration for SkyWater `sky130hd` at a 10 ns target period; its area, timing, and power results are implementation estimates rather than calibrated silicon measurements.
