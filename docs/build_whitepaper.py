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
    Hardware synthesis summary: the checked-in Yosys report lists FPGA array
    resource counts and a logic-depth timing proxy; it is not routed timing
    analysis.</p>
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
    <h1>3. Simulation Scope and Evaluation</h1>
    <p>The repository contains deterministic software models for logical
    operations, multi-sensor detection, distributed quiescence, routing, and
    multimodal fusion. Their outputs are model-specific and must not be read
    as physical measurements or as evidence that ACC wins under other
    workloads.</p>
    <p>Comparisons require the same observations, labels, information filters,
    and temporal decision windows for every method. A method-specific
    operation count is an accounting convention, not a measured instruction
    count or energy value. The benchmark source and its printed output define
    each scenario.</p>
    <p>The distributed simulation uses centralized credit accounting; it is
    not a distributed termination protocol. The routing and fusion studies
    are synthetic simulations. These scope limits apply even when a model
    produces favorable results.</p>
    <p>ACC also loses in existing synthetic studies: fault-detection F1 is
    0.552 for ACC propagation versus 0.617 for the neighbor rule, and the
    two-node stress-test F1 is 0.666 for ACC cluster versus 0.709 for
    Two-path. In the first study, ACC's mean logical operations are 313.3
    versus 154.9 for the neighbor rule.</p>
    """,
    """
    <h1>4. Telemetry Studies and Reproduction</h1>
    <h2>4.1 Synthetic FD001-shaped C-MAPSS benchmark</h2>
    <p>The default is deterministic synthetic FD001-shaped data. All methods
    receive the same confidence-filtered values and the same two-of-three
    persistence window. A separate run hides confidence labels from every
    method. These are model outputs, not measurements on NASA data.</p>
    <table class="dense"><thead><tr><th>Method</th><th>Ops, labels visible</th>
      <th>F1 visible</th><th>Glitch FPR visible</th><th>Ops, labels hidden</th>
      <th>F1 hidden</th><th>Glitch FPR hidden</th></tr></thead><tbody>
      <tr><td>Std EDQ</td><td>99,536</td><td>61.92%</td><td>1.39%</td>
      <td>99,750</td><td>59.50%</td><td>34.72%</td></tr>
      <tr><td>LIF-SNN</td><td>315,181</td><td>54.53%</td><td>5.09%</td>
      <td>315,260</td><td>55.58%</td><td>5.09%</td></tr>
      <tr><td>Multivariate EWMA</td><td>87,637</td><td>80.36%</td><td>55.56%</td>
      <td>87,490</td><td>87.81%</td><td>0.00%</td></tr>
      <tr><td>ACC</td><td>70,088</td><td>91.41%</td><td>0.00%</td>
      <td>70,021</td><td>91.41%</td><td>0.00%</td></tr>
    </tbody></table>
    <p class="small">The benchmark also reports precision, recall, and
    operation reductions for every method. Shared preprocessing and window
    work are excluded from method-specific operation totals. ACC recall is
    lower than Std EDQ in both runs and lower than LIF-SNN in the hidden-label
    run; hidden-label ACC precision is lower than EWMA.</p>
    <h2>4.2 Synthetic industrial telemetry</h2>
    <p>On this generated workload, ACC's reported recall is 99.72%, lower than
    the 99.93% reported by both periodic polling and Std EDQ. ACC's operation
    total is 31,502 versus 45,000 for polling and 75,510 for Std EDQ. The
    accounting charges event detection and queue operations to Std EDQ but a
    fixed aggregate read/check/decision to polling; these are logical model
    weights, not hardware costs.</p>
    <h2>4.3 Real-data study status</h2>
    <p>The Intel Berkeley Lab study uses the dataset's temperature readings
    and sensor locations, credits the dataset authors, and tunes only on the
    prescribed date range. No results are reported: the data host could not
    be resolved in the execution environment. The script has no synthetic
    fallback. Dataset-author names remain TODO pending verification on the
    source page.</p>
    <p class="small">The separate architecture scenario model uses assumptions
    and makes no performance claim about any commercial processor.</p>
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
    <p>Persistent per-node state and its controller are outside the FPGA array
    resource report; virtual contexts share service time and are not
    simultaneous lanes. No unreported generic-cell count is claimed here.</p>
    <h2>6.2 Credit Splitting &amp; Post-Synthesis Resource Report</h2>
    <p>When an active node spawns m neighbors, its remaining credit is split
    equally. Fixed-point credit splitting uses a deterministic
    <strong>32-cycle iterative restoring divider</strong> to preserve
    exactness with a fixed forwarding latency. The fixed iteration count makes forwarding
    latency deterministic; the RTL testbenches check that forwarding waits
    for the divider result.</p>
    <figure>{FIGURE_2}<figcaption><strong>Figure 2.</strong> Iterative credit
    division and exact remainder distribution before forwarding.</figcaption></figure>
    <div class="callout"><strong>Post-Synthesis Yosys Resource Report.</strong>
    Logic synthesis of the 4-node array (acc_fpga_top.sv) via Yosys using a
    32-cycle iterative restoring divider produces 1,757 LUTs, 1,578
    flip-flops, and a 27-level pre-LUT-map logic
    depth. Its 5.40 ns value is a logic-depth timing proxy, not a measured
    critical path or timing-closure result.</div>
    <p class="small">The delay/frequency is a pre-LUT-map logic-depth proxy
    (0.20 ns per level), not placement/routing static timing. Device-specific
    implementation and STA remain necessary to establish actual timing closure.</p>
    """,
    """
    <h1>7. Limitations, Related Work, and References</h1>
    <h2>7.1 Related work</h2>
    <p>Relevant areas include spreading activation, ACT-R, Soar, Rete,
    complex event processing, temporal databases, connected-component
    detection, and neuromorphic processors. TODO: verify claims and cite
    primary sources for each area before making detailed comparisons.
    Cluster growing is a known graph technique, not a new ACC contribution.
    TODO: add a verified primary-source citation for this statement.</p>
    <p class="small">The Intel Berkeley Lab dataset is credited to its
    authors. TODO: verify author names and cite the primary dataset page:
    https://db.csail.mit.edu/labdata//labdata.html.</p>
    <h2>7.2 Limitations</h2>
    <ol class="compact">
      <li><strong>Distributed termination:</strong> The actor study checks
      centralized credit conservation and empty queues; it is not a
      distributed Dijkstra–Scholten implementation or proof.</li>
      <li><strong>Hardware area and timing:</strong> The checked-in FPGA
      synthesis report records 1,757 LUTs, 1,578 flip-flops, and a
      27-level / 5.40 ns timing proxy; it is not routed STA, and no fabricated device
      or calibrated power measurement is claimed.</li>
      <li><strong>Physical memory:</strong> The PE RTL demonstrates context
      selection and filter isolation but not a backing-memory interface or
      snapshot/restore controller.</li>
      <li><strong>Benchmarks:</strong> Synthetic workloads and analytical
      competitor assumptions do not establish field performance or
      like-for-like silicon energy.</li>
    </ol>
    <h2>7.3 Conclusion</h2>
    <p>ACC combines explicit knowledge-state semantics, policy-separated
    cognitive processing, relevance-driven sparse activation, and a
    time-multiplexed execution model. The repository makes its simulations,
    RTL behavior, timing assumptions, and limitations inspectable. The
    32-cycle divider trades forwarding latency for a compact, predictable
    arithmetic path and exact fixed-point credit conservation.</p>
    <h2>Reproduction and references</h2>
    <p>Install repository dependencies and run <code>pytest tests/</code>.
    Hardware RTL testbenches use Icarus Verilog; synthesis uses Yosys.
    Benchmark entry points and synthesis scripts are documented in
    <code>README.md</code>. Formal equations and operational qualifications
    are available in <code>docs/ACC_Formal_Model_and_Math.md</code>.</p>
    <p class="references"><strong>Attribution.</strong> BOX, “Artificial
    Cognitive Computer (ACC): An Event-Driven, Context-Aware Cognitive
    Computing Architecture,” Unified Technical Whitepaper V3.3.0, December
    2026. ORCID: 0009-0004-8118-3626. DOI:
    https://doi.org/10.5281/zenodo.25765793. Documentation: CC BY 4.0;
    source code: Apache-2.0.</p>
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
