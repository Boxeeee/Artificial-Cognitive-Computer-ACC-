# ACC Remaining-Work Engineering Audit

**Audit date:** 2027-01-01  
**Repository baseline:** `origin/main` at `ffb87f9ddb673fc6a48475930bb62d7b3c6fdb17`  
**Scope:** Evidence-based review of the software, RTL, formal harness, test
suite, CI workflow, and engineering-status documents present at the baseline.

## Executive assessment

The repository is a research prototype with useful, increasingly testable
software primitives and a narrow QRA-oriented RTL demonstrator. It is not a
complete ACC processor or a production-ready distributed system. Versioned
in-memory context snapshots, exact software token tracking, local termination
accounting, deterministic synthetic benchmarks, selected RTL testbenches, and
bounded formal tasks exist. Their existence does not close the larger gaps in
durability, global termination, system architecture, real-workload evidence,
or physical implementation.

The most important remaining work is to define stable architectural contracts
before expanding implementation; make context, identity, replay, and
termination semantics survive retries, resets, and independent execution
units; and build evidence beyond software simulation and synthesis proxies.
Several items called out as gaps in `docs/GAP_ANALYSIS_V3_4.md` have since
received initial software support, but the document does not distinguish
those prototypes from production-complete solutions.

## Baseline evidence

The review found:

- `src/context_management.py` provides a thread-locked, in-memory
  `ContextStore` with versioned snapshots and a pending-event replay method.
- `src/distributed_control.py` provides an exact `(epoch, token)` set, a
  Bloom-filter probability helper, and a local activity/credit model.
- `hardware/qra_node_unit.sv` implements selected threshold, token-filter,
  request/acknowledge, virtual-node tag, and iterative credit-split behavior.
  `hardware/fpga/acc_fpga_top.sv` registers I/O around an array of those
  units.
- `hardware/formal/qra_node_unit.sby` defines 11 bounded tasks at depth 60.
  The checked properties cover selected reset, duplicate, divider, handshake,
  credit-conservation, and quiescence cases; the plan explicitly limits the
  claims to task assumptions and input cases.
- `tests/test_acc.py` contains 22 deterministic unit/integration tests,
  including the newer context, exact-ledger, local termination, and
  scalability cases. The README and hardware reports explicitly distinguish
  synthetic results, estimates, and timing proxies from field or silicon
  measurements.

## Remaining work, ordered by dependency and evidence impact

### 1. Freeze architectural contracts and measurable requirements

**Priority: foundational.** The future-architecture document leaves the ISA
and privileged model, execution-resource balance, memory consistency and
coherence, version negotiation, interconnect behavior, threat model, and
measurable workload targets open (`docs/ACC_FUTURE_HARDWARE_ARCHITECTURE.md`,
sections 3, 5, and 7–11). Without decisions on those contracts, a larger RTL
integration would risk encoding incompatible assumptions.

**Next evidence gate:** publish versioned DCR/CP/QRA/PE and message/context
contracts, capability and error behavior, ordering and reset semantics, and
quantitative workload and resource targets. Record unresolved choices rather
than treating architectural vision as implemented behavior.

### 2. Turn context snapshots and replay into a defined lifecycle

**Priority: high.** `ContextStore` is process-local memory, not a durable
checkpoint or hardware memory subsystem. `resume()` returns the pending events
and clears them in the stored snapshot in the same operation
(`src/context_management.py:49`). There is no acknowledgement/commit step or
durable transaction boundary if a consumer fails after resume. Snapshot
schemas, epoch migration, storage failure, and retention are also unspecified.
The existing tests establish basic in-process copying and node isolation, not
crash-safe replay or persistence (`tests/test_acc.py:31-54`).

**Next evidence gate:** specify snapshot schema/version compatibility,
atomic suspend/resume and replay acknowledgement, recovery after interruption,
and storage-failure behavior; test those guarantees against a persistent
backend before describing context handling as durable.

### 3. Define event identity and exact-once boundaries

**Priority: high for critical events.** `ExactTokenLedger` is an in-memory set;
its size is limited only when callers explicitly invoke `clear_epoch()`
(`src/distributed_control.py:19-41`). It has no capacity, persistence, or
recovery contract. The RTL uses a 64-bit Bloom vector and therefore remains
probabilistic. More specifically, `qra_node_unit.sv:54-56,97-100,151-156`
associates that one vector with only the currently remembered
`(active_node_id, active_epoch)`: switching to a different tuple replaces
the filter rather than preserving separate history per virtual node. Neither
mechanism establishes system-wide exactly-once execution. The software tests
cover same-epoch duplicate rejection and a false-positive formula, not
collision safety, reset/replay, capacity, or hardware context-switch
persistence.

**Next evidence gate:** define token uniqueness scope and epoch-wrap/reset
rules; specify capacity and overflow behavior for exact tracking; either
provide per-context hardware history or explicitly constrain its lifetime;
and test collisions, context re-entry, retries, and critical-event behavior.

### 4. Replace local accounting with a distributed termination protocol

**Priority: high before multi-unit claims.** `DistributedTerminationTracker`
models per-node counters and credit but is not a protocol for independent
units. Its `globally_quiescent()` implementation iterates over every local
state (`src/distributed_control.py:113-117`), so the class docstring's
"without a central scan" description does not match the implementation. The
model does not define message identity/idempotency, lost or duplicated
acknowledgements, retries, node failure, or concurrent event injection. The
architecture document correctly labels a production global protocol as
unimplemented (section 4.2).

**Next evidence gate:** specify the protocol and its failure assumptions,
prove or model-check safety under retries and resets, test concurrent
injection and message races, and demonstrate termination across independent
participants without relying on a global state scan.

### 5. Build the actual system around the RTL demonstrator

**Priority: architectural / long-term.** The RTL is not a general-purpose
processor, memory hierarchy, or multi-unit fabric. The current top-level is a
replicated set of QRA node units with registered signals; node context is
tagged, but no backing context memory/controller, operating-system/boot path,
general instruction execution, graphics/AI integration, or external
communication fabric is present. `docs/ACC_FUTURE_HARDWARE_ARCHITECTURE.md`
sections 2, 3, 5, 7–9 and 10 describe these as proposed or open.

**Next evidence gate:** implement against the contracts in item 1, beginning
with a minimal end-to-end software/RTL integration and explicit memory,
dispatch, observability, isolation, and error semantics. Do not equate node
replication or a tagged `node_id` interface with a complete virtualized
execution system.

### 6. Expand RTL and formal coverage to the claimed operating envelope

**Priority: high for hardware assurance.** The repository has simulation and
bounded formal infrastructure, but the proof scope is deliberately narrow.
The 11 depth-60 tasks cover listed conditions and selected credit/divisor
values; they do not prove all credit values/divisors, unbounded liveness,
physical timing, or integrated-system correctness
(`hardware/formal/qra_node_unit.sby`,
`docs/FORMAL_VERIFICATION_PLAN.md`). The gap analysis also identifies reset,
overflow, replay, and broader four-phase corner coverage as open
(`docs/GAP_ANALYSIS_V3_4.md`, section "Critical gaps").

**Next evidence gate:** add properties and randomized/directed tests for the
approved contract's full input ranges, reset during each protocol phase,
overflow and invalid inputs, epoch/context changes, and integration
boundaries. Retain the current bounded claims and report the exact assumptions
and parameter coverage for any additional proof.

### 7. Replace synthetic-only claims with representative data and methods

**Priority: evidence quality.** The published C-MAPSS fallback is deterministic
and synthetic FD001-shaped; it is not the NASA dataset. The README states that
the Intel Berkeley real-telemetry data was not downloaded and reports no
results for that study. The benchmark suite and tests provide reproducible
software evidence, but they do not establish deployment performance or
generalization. The README also records losing synthetic conditions and
operation-count limitations, which should remain visible.

**Next evidence gate:** verify dataset provenance and permissions, obtain and
record real dataset versions/splits, define leakage-resistant evaluation and
baseline parity, run reproducible ablations and stress cases, and publish
results including regressions and uncertainty. Keep synthetic and real-data
results clearly separated.

### 8. Establish physical implementation and measured hardware evidence

**Priority: hardware maturity.** The checked-in FPGA utilization result is a
Yosys resource report with a pre-map logic-depth timing proxy; it is not
placement/routing static timing analysis. The README and
`hardware/reports/README.md` mark ASIC sky130hd PPA as pending. There is no
board prototype, board-specific pin assignment, measured power, calibrated
energy, or fabricated silicon claim.

**Next evidence gate:** run target-specific place-and-route and timing closure,
then exercise a documented FPGA board with real workloads and measured power
and latency. Populate the ASIC report only from an actual completed flow, and
keep tool estimates separate from board measurements.

### 9. Refresh project status and verification documentation

`docs/GAP_ANALYSIS_V3_4.md` still presents its phase-one "critical gaps" and
"implemented in the next phase" lists without a current completion matrix.
The new software components partially address some entries, but the remaining
durability and production-protocol requirements above are still open.
`docs/FORMAL_VERIFICATION_PLAN.md:80` also says the remaining-work audit is
absent; that statement becomes stale now that this report exists.

**Next evidence gate:** update the status documents in a follow-up change with
dated states, links to implementation/evidence, and explicit residual
limitations. Keep this audit additive; it does not itself change those
documents or any implementation.

## Verification performed for this audit

- Python tests: **22 passed** using the repository's pinned requirements in a
  temporary virtual environment.
- RTL simulation: **not run**; Icarus Verilog is not installed in the current
  environment.
- Bounded formal suite: **not run**; SymbiYosys (`sby`) is not installed in
  the current environment. The repository CI workflow contains the formal
  setup and invokes all 11 tasks, but this audit does not claim a fresh CI run.
- No implementation, RTL, tests, or workflow files were changed as part of
  this audit.

## Bottom line

The next phase should prioritize architecture contracts, resilient context and
event lifecycle semantics, and a fault-aware distributed termination model.
Broader formal/RTL coverage and representative real-data evidence should
follow those contracts. A physical prototype and measured PPA are separate
gates, not conclusions supported by the current synthesis proxy or software
benchmarks.
