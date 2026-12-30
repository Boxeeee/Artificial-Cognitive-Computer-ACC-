#!/usr/bin/env python3
"""Build the seven-page ACC V3.3.0 whitepaper using headless Chromium."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "ACC_Whitepaper_V3_3_0_Final.pdf"
RUNNING_TITLE = "ACC Whitepaper V3.3.0 | BOX (ORCID: 0009-0004-8118-3626)"


FIGURE_1 = """
<svg viewBox="0 0 720 205" role="img" aria-label="ACC architecture">
  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4"
            orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1e3a8a"/></marker>
  </defs>
  <g fill="#eff6ff" stroke="#1e3a8a" stroke-width="2">
    <rect x="14" y="46" width="145" height="76" rx="8"/>
    <rect x="194" y="46" width="145" height="76" rx="8"/>
    <rect x="374" y="46" width="145" height="76" rx="8"/>
    <rect x="554" y="46" width="152" height="76" rx="8"/>
    <rect x="194" y="151" width="325" height="38" rx="7" fill="#dbeafe"/>
  </g>
  <g fill="#172554" font-family="Arial, sans-serif" text-anchor="middle">
    <text x="86" y="75" font-size="17" font-weight="700">DCR</text>
    <text x="86" y="98" font-size="12">Provenance + dual-time state</text>
    <text x="266" y="75" font-size="17" font-weight="700">CP</text>
    <text x="266" y="98" font-size="12">Inference → evaluation → gate</text>
    <text x="446" y="75" font-size="17" font-weight="700">QRA</text>
    <text x="446" y="98" font-size="12">Sparse, relevant activation</text>
    <text x="630" y="75" font-size="17" font-weight="700">PE</text>
    <text x="630" y="98" font-size="12">GALS execution + routing</text>
    <text x="356" y="176" font-size="13" font-weight="700">Shared infrastructure: context, credit, communication, memory</text>
  </g>
  <g stroke="#1e3a8a" stroke-width="2" marker-end="url(#arrow)">
    <path d="M159 84 H188"/><path d="M339 84 H368"/><path d="M519 84 H548"/>
  </g>
  <g stroke="#60a5fa" stroke-width="1.5" stroke-dasharray="4 4">
    <path d="M266 122 V145"/><path d="M446 122 V145"/>
  </g>
</svg>
"""

FIGURE_2 = """
<svg viewBox="0 0 720 205" role="img" aria-label="32-cycle restoring divider and credit forwarding">
  <defs>
    <marker id="arrow2" markerWidth="8" markerHeight="8" refX="7" refY="4"
            orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1e3a8a"/></marker>
  </defs>
  <g fill="#eff6ff" stroke="#1e3a8a" stroke-width="2">
    <rect x="18" y="60" width="140" height="66" rx="8"/>
    <rect x="196" y="60" width="160" height="66" rx="8"/>
    <rect x="394" y="60" width="132" height="66" rx="8"/>
    <rect x="564" y="60" width="138" height="66" rx="8"/>
  </g>
  <g fill="#172554" font-family="Arial, sans-serif" text-anchor="middle">
    <text x="88" y="87" font-size="15" font-weight="700">Credit Cᵢ</text>
    <text x="88" y="108" font-size="12">neighbor count m</text>
    <text x="276" y="86" font-size="14" font-weight="700">Restoring divide</text>
    <text x="276" y="108" font-size="12">32 deterministic cycles</text>
    <text x="460" y="87" font-size="15" font-weight="700">Quotient +</text>
    <text x="460" y="108" font-size="15" font-weight="700">remainder</text>
    <text x="633" y="87" font-size="15" font-weight="700">Forwarded</text>
    <text x="633" y="108" font-size="15" font-weight="700">credit</text>
  </g>
  <g stroke="#1e3a8a" stroke-width="2" marker-end="url(#arrow2)">
    <path d="M158 93 H190"/><path d="M356 93 H388"/><path d="M526 93 H558"/>
  </g>
  <path d="M460 134 V165 H88 V134" fill="none" stroke="#60a5fa"
        stroke-width="1.5" stroke-dasharray="4 4"/>
  <text x="274" y="184" fill="#1e3a8a" font-family="Arial, sans-serif"
        font-size="12" text-anchor="middle">Conservation: distributed shares sum exactly to Cᵢ</text>
</svg>
"""

PAGES = [
    f"""
    <div class="title-kicker">UNIFIED TECHNICAL WHITEPAPER · V3.3.0</div>
    <h1>Artificial Cognitive Computer</h1>
    <p class="subtitle">An Event-Driven, Context-Aware Cognitive Computing Architecture</p>
    <div class="metadata">
      <strong>Document:</strong> Unified Technical Whitepaper V3.3.0
      <span class="sep">|</span><strong>Inventor / Author:</strong> BOX
      (ORCID: 0009-0004-8118-3626)
      <span class="sep">|</span><strong>Date:</strong> December 2026
    </div>
    <h2>Abstract</h2>
    <p>The Artificial Cognitive Computer (ACC) is an event-driven architecture
    that combines a provenance-aware Dynamic Cognitive Representation (DCR),
    a policy-separated Cognitive Processing (CP) path, and a Quiescent Reactive
    Architecture (QRA) to limit computation to relevant activity. Its physical
    execution model uses context-tagged, time-multiplexed processing elements
    and permits node-local persistent state to reside in tile memory. The
    repository provides deterministic simulation studies, formal operational
    semantics, synthesizable SystemVerilog, and reproducible verification.
    Hardware synthesis summary: verified via Yosys (4-node array: 1,757 LUTs,
    1,578 flip-flops, 27 logic levels, ~185.19 MHz timing-closed proxy).</p>
    <div class="callout"><strong>Scope.</strong> Results are software
    simulations and synthesis-flow estimates. They do not claim fabricated
    silicon or calibrated hardware-energy measurements; the frequency is a
    logic-depth proxy, not routed static timing analysis.</div>
    <h2>Contributions</h2>
    <ol class="compact">
      <li>Dual-time, confidence-aware state with provenance and conflict quarantine.</li>
      <li>Separate inference, evaluation, decision, and policy-controlled execution.</li>
      <li>Adaptive sparse activation, cycle suppression, and a time-multiplexed GALS PE.</li>
      <li>Reproducible benchmarks and a synthesis result using an iterative divider.</li>
    </ol>
    """,
    f"""
    <h1>1. Architecture and System Model</h1>
    <p>ACC organizes cognition around four interacting dimensions. The
    architecture is a design proposal with an executable software and RTL
    proof of concept; proposed distributed semantics are distinguished from
    what the centralized simulations currently implement.</p>
    <figure>{FIGURE_1}<figcaption><strong>Figure 1.</strong> ACC data path.
    Shared infrastructure supplies context, credit, communication, and
    persistent-memory services across the four dimensions.</figcaption></figure>
    <table>
      <thead><tr><th>Dimension</th><th>Role</th><th>Key mechanism</th></tr></thead>
      <tbody>
      <tr><td><strong>DCR</strong></td><td>Represents entities, properties,
      typed relations, states, events, and contexts.</td><td>Dual-time auditing
      (t<sub>valid</sub>, t<sub>record</sub>), provenance, conflict quarantine.</td></tr>
      <tr><td><strong>CP</strong></td><td>Controls cognitive decisions.</td>
      <td>Inference and independent evaluation precede a policy execution gate.</td></tr>
      <tr><td><strong>QRA</strong></td><td>Controls event propagation.</td>
      <td>Adaptive relevance thresholds, local wake-up, urgency bypass.</td></tr>
      <tr><td><strong>PE</strong></td><td>Maps logical nodes to physical execution.</td>
      <td>Time-multiplexed GALS element, node context, clock gating, tile memory.</td></tr>
      </tbody>
    </table>
    <h2>1.1 Physical mapping</h2>
    <p>A PE accepts a node context and can serve up to
    M = 2<sup>NODE_ID_WIDTH</sup> virtual nodes (1,024 at the default width of
    10). Node-local persistent state belongs in external or tile-local ReRAM,
    MRAM, or SRAM; the PE returns the context with forwarded work. Sharing one
    PE amortizes logic area and static leakage, at the cost of serial service.</p>
    <div class="callout">The active epoch Bloom filter is scoped to the selected
    node context. Context switching does not imply a backing-memory interface
    or automatic snapshot/restore of filter state.</div>
    """,
    """
    <h1>2. Formal Semantics and Energy Model</h1>
    <h2>2.1 Dynamic Cognitive Representation</h2>
    <p>A DCR state at recording time t<sub>r</sub> is the six-tuple
    D(t<sub>r</sub>) = ⟨E, P, R, S, V, C⟩. P maps an entity at dual time
    (t<sub>v</sub>, t<sub>r</sub>) to a value, confidence c ∈ [0,1], and
    provenance source. R contains directed typed relations with coupling
    weight w<sub>ij</sub> ∈ [0,1].</p>
    <div class="equation">Conflict(o<sub>new</sub>) =
    I(|v<sub>new</sub> − v<sub>prev</sub>| &gt; Δ<sub>max</sub>(e<sub>i</sub>)
    ∧ c<sub>new</sub> &lt; θ<sub>trust</sub>)</div>
    <p>Observations append to an immutable log ordered by valid occurrence
    time. A conflicting, low-confidence observation is quarantined and cannot
    update active state.</p>
    <h2>2.2 Quiescent activation and cycle control</h2>
    <div class="equation">Wake(i,k) iff Φ<sub>k</sub> ≥ Θ<sub>i</sub>(t),
    &nbsp; Θ<sub>i</sub>(t) = Θ<sub>base</sub> + α ρ<sub>local</sub>(t)
    I(U<sub>k</sub> &lt; U<sub>crit</sub>)</div>
    <p>Urgency U<sub>k</sub> ≥ U<sub>crit</sub> bypasses damping. Cyclic
    propagation attenuates as
    Φ<sup>(d+1)</sup><sub>j</sub> = Φ<sup>(d)</sup><sub>i</sub> γw<sub>ij</sub>,
    γ ∈ (0,1); event-epoch tokens suppress duplicate work.</p>
    <h2>2.3 Credit and quiescence</h2>
    <p>An empty local queue does not prove global quiescence. The proposed
    invariant is Σ<sub>j∈Returned</sub>C<sub>j</sub> = C<sub>total</sub> and
    every node queue empty. The distributed benchmark uses centralized credit
    accounting and does not implement Dijkstra–Scholten.</p>
    <h2>2.4 Five-term physical energy accounting</h2>
    <div class="equation">E<sub>total</sub> = E<sub>compute</sub> +
    E<sub>memory</sub> + E<sub>communication</sub> + E<sub>idle</sub> +
    E<sub>control</sub></div>
    <table><thead><tr><th>Term</th><th>Model</th></tr></thead><tbody>
      <tr><td>Compute</td><td>N<sub>ops</sub> · e<sub>alu</sub></td></tr>
      <tr><td>Memory</td><td>N<sub>read</sub>e<sub>rd</sub> +
      N<sub>write</sub>e<sub>wr</sub></td></tr>
      <tr><td>Communication</td><td>N<sub>hops</sub>(e<sub>link</sub> +
      e<sub>router</sub>)</td></tr>
      <tr><td>Idle</td><td>N · P<sub>retention</sub> · T</td></tr>
      <tr><td>Control</td><td>N<sub>events</sub>e<sub>gate</sub> +
      N<sub>active</sub>e<sub>credit</sub></td></tr>
    </tbody></table>
    <p class="small">These are model assumptions, not calibrated device measurements.</p>
    """,
    """
    <h1>3. Reproducible Benchmark Results</h1>
    <h2>3.1 Logical operation savings</h2>
    <p>Deterministic 10,000-node workloads compare ACC with standard
    event-driven quiescence (Std EDQ).</p>
    <table><thead><tr><th>Pattern</th><th>Events</th><th>ACC ops</th>
      <th>Std EDQ ops</th><th>Reduction</th></tr></thead><tbody>
      <tr><td>Sparse</td><td>20</td><td>374</td><td>760</td><td>50.79%</td></tr>
      <tr><td>Noisy</td><td>500</td><td>500</td><td>19,000</td><td>97.37%</td></tr>
      <tr><td>Bursty</td><td>300</td><td>5,952</td><td>11,400</td><td>47.79%</td></tr>
      <tr><td>Adversarial</td><td>50</td><td>150</td><td>1,900</td><td>92.11%</td></tr>
    </tbody></table>
    <h2>3.2 Paired multi-sensor fault detection</h2>
    <p>On a single snapshot, ACC Cluster reaches F1 = 0.798 (precision 0.668,
    recall 1.000), versus Two-Path 0.759 and Local Threshold 0.619. With a
    5-snapshot, 2-of-3 persistence filter, F1 = 0.957 (precision 0.921,
    recall 1.000); paired 95% confidence-interval gains over Two-Path are
    +0.012 to +0.027.</p>
    <h2>3.3 Distributed quiescence</h2>
    <p>For 1,000 cyclic nodes and 2,003 messages, the asynchronous actor study
    verifies exact credit conservation (1.0), empty queues, zero deadlocks and
    livelocks, and 0.0188 ms mean message latency.</p>
    <h2>3.4 Topology and routing</h2>
    <p>In a 5,000-node small-world topology (k = 25), adaptive damping limits
    moderate events to 1 node (0.02%) while critical events wake 28 (0.56%).</p>
    <table><thead><tr><th>5,000-node mesh; 512-packet burst</th>
      <th>Flat XY/YX</th><th>8×8 hierarchy</th></tr></thead><tbody>
      <tr><td>Mean / worst-case hops</td><td>15.40 / 114</td><td>7.21 / 23</td></tr>
      <tr><td>Link collisions</td><td>4.10%</td><td>0.16%</td></tr>
      <tr><td>Peak lane load</td><td>3</td><td>2</td></tr>
    </tbody></table>
    <p class="small">The hierarchical conservative configured bound is 44 hops.
    Collision results assume four independently arbitrated lanes and
    load-aware selection; they are not a single-wire comparison.</p>
    """,
    """
    <h1>4. Benchmark Results and Reproduction</h1>
    <h2>4.1 FD001-shaped telemetry anomaly detection</h2>
    <p>Results use a deterministic synthetic FD001-shaped dataset with 216
    injected sensor-noise bursts.</p>
    <table class="dense"><thead><tr><th>Architecture</th><th>Precision</th>
      <th>Recall</th><th>F1</th><th>FPR*</th><th>Ops saved vs EDQ</th>
      <th>vs LIF</th><th>vs EWMA</th></tr></thead><tbody>
      <tr><td>Std EDQ</td><td>40.48%</td><td>100.00%</td><td>57.63%</td>
      <td>52.31%</td><td>0.00%</td><td>-216.05%</td><td>-14.01%</td></tr>
      <tr><td>LIF-SNN</td><td>41.05%</td><td>97.45%</td><td>57.77%</td>
      <td>11.57%</td><td>-216.05%</td><td>0.00%</td><td>-260.34%</td></tr>
      <tr><td>Multivariate EWMA</td><td>79.91%</td><td>90.86%</td><td>85.03%</td>
      <td>26.39%</td><td>12.29%</td><td>72.25%</td><td>0.00%</td></tr>
      <tr><td><strong>Proposed ACC</strong></td><td><strong>86.19%</strong></td>
      <td><strong>97.31%</strong></td><td><strong>91.41%</strong></td>
      <td><strong>0.00%</strong></td><td><strong>25.36%</strong></td>
      <td><strong>76.38%</strong></td><td><strong>14.90%</strong></td></tr>
    </tbody></table>
    <p class="small">* FPR on injected bursts. Negative operation savings mean
    more operations than the comparison baseline.</p>
    <h2>4.2 Fusion and illustrative competitor model</h2>
    <p>On 2,000 deterministic synthetic samples with noisy 12-bin acoustic
    and vibration streams (Gaussian σ = 0.9), temporal nearest-template
    fusion reaches 83.9% acoustic-only, 83.2% vibration-only, and 92.4%
    fused accuracy. This is not a real-sensor dataset.</p>
    <p>The competitor model compares a periodic ARM Cortex-M4 MCU and
    event-triggered accelerator with Loihi-class and TrueNorth-class SNN
    models and the ACC event tile. It reports modeled pJ/event and latency
    for sparse 1,000-event/s telemetry; queueing, memory, sensor I/O, and
    shared-system costs are excluded. Inputs and outputs are illustrative,
    not measured competitor silicon results.</p>
    <h2>4.3 Data and invocation</h2>
    <p class="small">C-MAPSS benchmark accepts local raw FD001 data or an
    explicit download option; with neither, deterministic synthetic data is
    used. Benchmark results are reproducible model outputs, not field trials.</p>
    """,
    f"""
      <h1>5–6. Hardware Realization and Credit Splitting</h1>
      <h2>5.1 Repository Paths</h2>
      <p><code>benchmarks/benchmark_suite.py</code>;
      <code>experiments/dense_topology_study.py</code>;
      <code>experiments/evidence_study.py</code>;
      <code>experiments/distributed_quiescence_sim.py</code>;
      <code>benchmarks/nasa_cmapss_benchmark.py</code>;
      <code>benchmarks/cognitive_fusion_benchmark.py</code>;
      <code>src/pe_energy_estimator.py</code>;
      <code>benchmarks/competitor_benchmark.py</code>;
      <code>hardware/qra_node_unit.sv</code>;
      <code>hardware/fpga/acc_fpga_top.sv</code>.</p>
      <h2>6.1 Time-multiplexed GALS PE</h2>
    <p><code>hardware/qra_node_unit.sv</code> implements a clock-gated GALS
    processing element with a 10-bit virtual-node context, context-scoped
    64-bit active epoch Bloom filter, four-phase req/ack handshake, and
    quiescent clock gating. <code>hardware/fpga/acc_fpga_top.sv</code>
    instantiates the four-node FPGA array.</p>
    <p>Generic synthesis of one physical PE reports 7,836 generic cells,
    including 112 flip-flops and no memory blocks. At M = 1,024, this is a
    simple 7.65 generic cells and 0.11 PE flip-flops per virtual node.
    Persistent per-node state and its controller are outside this PE count;
    virtual contexts share service time and are not simultaneous lanes.</p>
    <h2>6.2 Credit Splitting &amp; Post-Synthesis Resource Report</h2>
    <p>When an active node spawns m neighbors, its remaining credit is split
    equally. Fixed-point credit splitting uses a deterministic
    <strong>32-cycle iterative restoring divider</strong> to preserve
    exactness while closing timing. The fixed iteration count makes forwarding
    latency deterministic; the RTL testbenches check that forwarding waits
    for the divider result.</p>
    <figure>{FIGURE_2}<figcaption><strong>Figure 2.</strong> Iterative credit
    division and exact remainder distribution before forwarding.</figcaption></figure>
    <div class="callout"><strong>Post-Synthesis Yosys Resource Report.</strong>
    Logic synthesis of the 4-node array (acc_fpga_top.sv) via Yosys using a
    32-cycle iterative restoring divider produces a compact footprint of
    1,757 LUTs and 1,578 flip-flops with a 27-level critical path
    (~5.40 ns / 185.19 MHz proxy), meeting the 100 MHz Xilinx Artix-7 timing
    target.</div>
    <p class="small">The delay/frequency is a pre-LUT-map logic-depth proxy
    (0.20 ns per level), not placement/routing static timing. Device-specific
    implementation and STA remain necessary to establish actual timing closure.</p>
    """,
    """
    <h1>7. Limitations, Conclusion, and References</h1>
    <h2>7.1 Limitations</h2>
    <ol class="compact">
      <li><strong>Distributed termination:</strong> The actor study checks
      centralized credit conservation and empty queues; it is not a
      distributed Dijkstra–Scholten implementation or proof.</li>
      <li><strong>Hardware area and timing:</strong> The FPGA synthesis proxy
      reports (1,757 LUTs, 1,578 flip-flops across a 4-node array). Its
      27-level / ~5.40 ns estimate is not routed STA, and no fabricated device
      or calibrated power measurement is claimed.</li>
      <li><strong>Physical memory:</strong> The PE RTL demonstrates context
      selection and filter isolation but not a backing-memory interface or
      snapshot/restore controller.</li>
      <li><strong>Benchmarks:</strong> Synthetic workloads and analytical
      competitor assumptions do not establish field performance or
      like-for-like silicon energy.</li>
    </ol>
    <h2>7.2 Conclusion</h2>
    <p>ACC combines explicit knowledge-state semantics, policy-separated
    cognitive processing, relevance-driven sparse activation, and a
    time-multiplexed execution model. The repository makes its simulations,
    RTL behavior, timing assumptions, and limitations inspectable. The
    32-cycle divider trades forwarding latency for a compact, predictable
    arithmetic path and exact fixed-point credit conservation.</p>
    <h2>Reproduction and source references</h2>
    <p>Install repository dependencies and run <code>pytest tests/</code>.
    Hardware RTL testbenches use Icarus Verilog; synthesis uses Yosys.
    Benchmark entry points and synthesis scripts are documented in
    <code>README.md</code>. Formal equations and operational qualifications
    are available in <code>docs/ACC_Formal_Model_and_Math.md</code>.</p>
    <p class="references"><strong>Attribution.</strong> BOX, “Artificial
    Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive
    Computing Architecture,” Unified Technical Whitepaper V3.3.0, December
    2026. ORCID: 0009-0004-8118-3626. Documentation: CC BY 4.0; source code:
    Apache-2.0.</p>
    """,
]


CSS = """
@page { size: Letter; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: Arial, Helvetica, sans-serif; color: #172033;
       font-size: 9.2pt; line-height: 1.34; }
.page { height: 11in; width: 8.5in; padding: .72in .70in .70in;
        position: relative; overflow: hidden; page-break-after: always;
        break-after: page; }
.page:last-child { page-break-after: auto; break-after: auto; }
header, footer { position: fixed; left: .70in; right: .70in; color: #64748b;
                 font-size: 7.4pt; }
header { top: .30in; border-bottom: .6pt solid #cbd5e1; padding-bottom: 5pt; }
footer { bottom: .28in; border-top: .6pt solid #cbd5e1; padding-top: 5pt; }
h1, h2, h3 { color: #1e3a8a; line-height: 1.16; }
h1 { font-size: 19pt; margin: 0 0 12pt; }
h2 { font-size: 12.2pt; margin: 12pt 0 5pt; }
h3 { font-size: 10pt; margin: 9pt 0 4pt; }
p { margin: 0 0 7pt; }
.title-kicker { color: #1e3a8a; font-weight: 700; font-size: 10pt;
                letter-spacing: 1.2pt; margin: 34pt 0 12pt; }
.page:first-of-type h1 { font-size: 29pt; margin-bottom: 4pt; }
.subtitle { font-size: 14pt; color: #334155; margin-bottom: 17pt; }
.metadata { border-top: 2pt solid #1e3a8a; border-bottom: 1pt solid #cbd5e1;
            padding: 8pt 0; margin-bottom: 14pt; font-size: 8.6pt; }
.sep { color: #94a3b8; padding: 0 4pt; }
.callout { background: #eff6ff; border-left: 3pt solid #3b82f6; padding: 8pt 10pt;
           margin: 8pt 0; }
.equation { background: #f8fafc; border: .6pt solid #cbd5e1; padding: 7pt 9pt;
            margin: 7pt 0; text-align: center; color: #172554;
            font-family: Georgia, serif; font-size: 10.1pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 9pt;
        font-size: 8.1pt; }
th { background: #1e3a8a; color: white; text-align: left; font-weight: 700; }
th, td { padding: 4pt 5pt; border: .55pt solid #cbd5e1; vertical-align: top; }
tbody tr:nth-child(even) { background: #f8fafc; }
table.dense { font-size: 6.7pt; }
table.dense th, table.dense td { padding: 3.4pt 3pt; }
figure { margin: 8pt 0; text-align: center; }
svg { width: 100%; max-height: 2.45in; }
figcaption { margin-top: 2pt; text-align: left; color: #475569; font-size: 7.6pt; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.5pt;
       color: #1e3a8a; overflow-wrap: anywhere; }
ol { padding-left: 17pt; margin: 4pt 0 8pt; }
li { margin-bottom: 4pt; }
.compact li { margin-bottom: 3pt; }
.small { font-size: 7.6pt; color: #475569; }
.references { margin-top: 13pt; padding-top: 8pt; border-top: 1pt solid #cbd5e1; }
"""


def find_chromium() -> str:
    configured = os.environ.get("CHROME_BIN")
    candidates = [configured] if configured else []
    candidates += ["google-chrome", "chromium", "chromium-browser", "chrome"]
    for candidate in candidates:
        if candidate and shutil.which(candidate):
            return shutil.which(candidate) or candidate
    raise RuntimeError(
        "Chromium was not found. Install Chromium or set CHROME_BIN to its executable."
    )


def render_html() -> str:
    page_markup = "\n".join(
        f'<section class="page">{content}</section>' for content in PAGES
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{RUNNING_TITLE}</title>
<style>{CSS}</style></head><body>
<header>{RUNNING_TITLE}</header><footer>{RUNNING_TITLE}</footer>
{page_markup}
</body></html>"""


def page_count(pdf: bytes) -> int:
    pages = re.findall(rb"/Type\s*/Page\b", pdf)
    if pages:
        return len(pages)
    match = re.search(rb"/Type\s*/Pages\b.*?/Count\s+(\d+)", pdf, re.S)
    return int(match.group(1)) if match else 0


def main() -> None:
    if len(PAGES) != 7:
        raise RuntimeError(f"Expected seven content pages, found {len(PAGES)}.")
    chromium = find_chromium()
    with tempfile.TemporaryDirectory(prefix="acc-whitepaper-") as temp_dir:
        temp = Path(temp_dir)
        html_path = temp / "whitepaper.html"
        pdf_path = temp / "whitepaper.pdf"
        profile_path = temp / "chrome-profile"
        html_path.write_text(render_html(), encoding="utf-8")
        command = [
            chromium,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            f"--user-data-dir={profile_path}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        result = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=120
        )
        if result.returncode:
            raise RuntimeError(
                f"Chromium PDF generation failed:\n{result.stderr.strip()}"
            )
        if not pdf_path.is_file():
            raise RuntimeError("Chromium completed without creating the PDF.")
        pdf = pdf_path.read_bytes()
        if not pdf.startswith(b"%PDF-"):
            raise RuntimeError("Chromium output is not a valid PDF file.")
        generated_pages = page_count(pdf)
        if generated_pages != 7:
            raise RuntimeError(
                f"Expected a seven-page PDF, but Chromium generated {generated_pages}."
            )
        OUTPUT.write_bytes(pdf)
    print(f"Generated {OUTPUT.relative_to(ROOT)} ({page_count(OUTPUT.read_bytes())} pages)")


if __name__ == "__main__":
    main()
