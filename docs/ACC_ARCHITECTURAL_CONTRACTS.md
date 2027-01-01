# ACC Architectural Contracts Registry

**Registry version:** 0.1.0<br>
**Status:** Normative for the interface rules stated as established below;
incomplete contract areas remain explicitly open.<br>
**Scope:** Terms, ownership, evolution rules, and the prioritized contract
work required to integrate ACC software, RTL, and independent ACC units.

This registry preserves the ACC target as one general-purpose architectural
unit supporting conventional computing, graphics/data-parallel work,
AI-oriented work, and event-driven work. Those are capabilities of the
unified architecture, not separate processor products. Multiple ACC units
may be connected into larger configurations. The physical organization may
use different resources, tiles, or package boundaries without changing the
architectural responsibilities below.

This document does not add implementation behavior. Where an interface is
marked `OPEN` or `PROPOSED`, it is not a frozen interface requirement.
Existing source and RTL behavior remains the baseline for implemented
components; future requirements must be reconciled explicitly rather than
silently treated as implemented or used to justify reimplementing a completed
component.

## 1. Canonical glossary and hierarchy

The hierarchy is an architectural relationship, not a required floorplan:

```text
ACC system
└── one or more ACC units
    ├── one or more tiles (optional implementation partition)
    │   ├── execution resources / PEs
    │   └── local storage and communication resources
    └── architectural control, memory, and external interfaces
```

| Term | Canonical meaning |
|---|---|
| **ACC unit** | One coherent general-purpose ACC architectural unit. It supports conventional computing and may provide graphics/data-parallel, AI, and event-driven execution capabilities. It is not synonymous with a QRA node or an individual execution resource. An ACC system may contain multiple units. |
| **Execution resource / PE** | A physical resource that executes dispatched work. **PE** in the component-ownership tables means the **Physical Execution responsibility**: mapping logical work and context to physical resources. A physical processing-element instance is one possible implementation of that responsibility, not the entire ACC unit. |
| **Tile** | An optional locality and implementation partition that may group execution resources, local state/storage, and communication/control. The architecture does not require a fixed tile size, memory technology, or one-PE-per-tile mapping. |
| **Logical node** | A software/architectural identity for a DCR/QRA-addressable entity, state, or unit of event work. A logical node is not inherently a physical core, tile, ACC unit, or independently scheduled thread. Its exact relation to DCR entities is a contract decision in C-01/C-03. |
| **Virtual node** | A logical node whose work or context is mapped onto a physical execution resource without reserving a dedicated simultaneously executing resource. `node_id` in the current RTL is a context tag; it does not by itself implement a scheduler, persistent state store, or 1,024-way simultaneous execution. |
| **Context** | Versioned state and metadata needed to interpret or resume work for a logical node or execution scope. It may include active state, short-/long-term state, and pending events where an applicable contract defines them. The software `ContextStore` is an in-memory snapshot/replay primitive, not a durable database or hardware memory subsystem. |
| **Event** | A typed occurrence or work item offered to the architecture. Depending on its contract, it may carry identity, epoch, payload, time, provenance, confidence, urgency, and context. Event arrival does not by itself imply QRA activation, a CP decision, or permission to execute an action. |
| **Participant** | An independently addressed actor in a protocol contract. A participant may be an ACC unit or another explicitly declared endpoint. Each protocol profile must state which state, failure, and termination boundary a participant represents; the term does not assume one participant per PE or tile. |

Use these terms consistently in interface documents. In particular, do not
use “node,” “PE,” “tile,” and “ACC unit” interchangeably.

## 2. Document authority and precedence

Each source has a distinct authority. Precedence is scoped to the kind of
claim; it is not permission to silently rewrite a lower-level source.

| Source | Authority |
|---|---|
| `docs/ACC_FUTURE_HARDWARE_ARCHITECTURE.md` | Architectural vision and proposed system direction. It preserves the unified general-purpose unit and scalable multi-unit target; it does not establish that a proposed capability is implemented. |
| `docs/ACC_Formal_Model_and_Math.md` | Mathematical model and proposed semantics. An equation is not an implemented interface unless adopted in this registry and realized in source/RTL. |
| `docs/ACC_ARCHITECTURAL_CONTRACTS.md` | Normative interface contracts only where this registry states a rule as **Established**. It owns the contract index and explicitly unresolved decisions. `OPEN` and `PROPOSED` entries are not frozen specifications. |
| RTL and source code | Authority for actual implemented behavior at the referenced revision. Code does not, by itself, establish architectural intent, cross-version compatibility, or correctness beyond its tests/proofs. |
| `docs/FORMAL_VERIFICATION_PLAN.md`, formal task configuration, and CI results | Authority for the exact properties attempted and evidence from a particular run. Every claim is bounded by the task, assumptions, inputs, parameters, tool versions, and run result. A workflow definition is not a passing run. |

When sources disagree:

1. Use the registry for an established interface rule.
2. Use source/RTL to describe what the current revision actually does.
3. Record a conformance gap or unresolved decision; do not silently change
   component behavior or claim the mismatch is resolved.
4. Use formal plans and CI artifacts only for the properties and run they
   actually cover.
5. Keep vision and mathematical-model statements labeled as proposed until
   adopted as a contract and implemented.

## 3. Status vocabulary

Every contract-index entry has one status. Status describes maturity of that
contract scope, not the maturity of the entire ACC architecture.

| Status | Meaning |
|---|---|
| **IMPLEMENTED** | The stated behavior exists in source or RTL at the referenced revision. This label alone does not mean it is verified or complete for a broader architecture. |
| **VERIFIED_BOUNDED** | Evidence exists for the stated property only under its documented test/formal assumptions, inputs, parameters, bounds, and tool/run conditions. It is not an unbounded or universal guarantee. |
| **PROPOSED** | A target behavior or direction is documented, but it is not implemented as that contract. |
| **OPEN** | A required decision or contract detail is unresolved; there is no complete normative behavior to implement against. |
| **DEFERRED** | Work is intentionally outside the current contract-freeze scope. This is not equivalent to implemented, unnecessary, or permanently rejected. |

A status change requires a dated evidence/reference update. In particular,
verification evidence does not promote an unimplemented feature to
`IMPLEMENTED`, and an implementation does not promote itself to
`VERIFIED_BOUNDED`.

## 4. Component ownership boundaries

These are responsibility boundaries, not a redesign of existing components.
Cross-cutting services may support a component without taking ownership of
its semantics.

| Component | Owns | Does not own |
|---|---|---|
| **DCR — Dynamic Cognitive Representation** | Meaning and lifecycle of entities, state, observations, typed relations, valid/record time, provenance, confidence, history, and conflict/quarantine semantics. | Wake-up/routing policy, CP action authorization, or physical placement of state. |
| **CP — Cognitive Processing** | Separation and contracts for inference, independent evaluation, decision, and policy-controlled execution authorization. | Canonical observation storage, transport retries, event propagation, or physical resource mapping. |
| **QRA — Quiescent Reactive Architecture** | Event admission and selective activation, relevance/urgency/threshold behavior, propagation policy, and the architectural contract for activity/termination behavior. | DCR’s evidence semantics, CP’s policy authority, or PE’s physical mapping. Current local RTL state is not a production global-termination protocol. |
| **PE — Physical Execution** | Mapping dispatched logical work and context to available physical resources, and reporting execution completion/error through its boundary. | Redefining DCR, CP, or QRA semantics; asserting that a context tag is a complete scheduler or memory system. |

`ContextStore` and `ExactTokenLedger` are supporting software primitives:
the former does not imply durable hardware storage; the latter does not imply
a complete distributed or hardware exact-once protocol. The registry does not
reassign their existing behavior to DCR, CP, QRA, or PE.

## 5. Contract ownership, versioning, and compatibility

### 5.1 Ownership

Each contract has one accountable architectural owner, listed in the index.
The owner maintains its semantics, status, dependencies, and compatibility
notes. Shared contracts have a named cross-component owner (Architecture /
System Integration) and identify affected component owners. Ownership does
not imply that the owner implements every participating component.

The project has not named individual teams or a governance body; assigning
those people/roles is an open project decision. Until assigned, the owner
labels in this registry are responsibility labels, not organizational claims.

### 5.2 Contract identity and versions

- Give every independently consumable contract a stable ID (`C-00`, `C-01`,
  etc.) and its own version. A document version is not a substitute for an
  interface/schema version.
- Use `MAJOR.MINOR.PATCH` as the registry’s versioning principle:
  incompatible required-field or semantic changes require a new major;
  backward-compatible optional additions use a minor; clarifications with no
  behavior change use a patch.
- Published versions are immutable references. A new version must state
  migration, compatibility, or explicit incompatibility behavior.
- Every field/operation must identify required versus optional content,
  capability dependencies, errors, and observable side effects.
- No version number, wire encoding, capability ID, or schema migration is
  implied for an `OPEN` or `PROPOSED` contract; those are decisions to resolve
  before implementation.

### 5.3 Compatibility and unsupported versions

- Compatibility is guaranteed only for contract versions and capabilities
  explicitly declared supported by a unit/profile. Processor-generation
  numbers do not imply capabilities.
- Optional features require explicit capability discovery or negotiation.
  Software may use a documented general-purpose fallback where one exists;
  it must not infer feature availability from physical placement.
- A receiver that encounters an unsupported required contract version,
  required field, or capability must reject the operation explicitly before
  performing semantic side effects. It must not reinterpret, silently drop,
  or downgrade required semantics.
- The rejection must identify the unsupported contract/version or capability
  and the supported alternative, when known. A sender may retry using an
  explicitly supported compatible version; fallback is never an implicit
  reinterpretation.
- Unsupported persisted context remains unmodified unless an explicitly
  versioned migration succeeds. Migration failure is reported; lossy
  conversion is not silent.
- The exact error encoding, negotiation handshake, migration tooling, and
  support lifetime remain decisions under C-10.

## 6. Prioritized contract index

Status applies to the contract scope described in the row. For example,
C-04’s `VERIFIED_BOUNDED` status applies only to the existing local RTL
handshake/credit-split evidence; payload lifetime, recovery, and future
extensions remain open.

| Priority / ID | Contract and owner | Status | Depends on | Unresolved decisions / scope |
|---|---|---|---|---|
| **P0 C-00** | Shared vocabulary, identifiers, numeric/time types — **Architecture / System Integration** | **OPEN** | — | Entity vs logical-node identity; unit/participant namespaces; event/token/epoch uniqueness and lifetime; clock domains; encodings, ranges, rounding, saturation, and invalid values. |
| **P0 C-01** | DCR observation and history — **DCR** | **OPEN** | C-00 | Required observation/provenance fields; out-of-order/tied-time order; conflict thresholds and policy ownership; history retention, concurrency, durability, and quarantine resolution. Existing mathematical semantics are proposed; source examples are limited. |
| **P0 C-02** | CP result, decision, and execution authorization — **CP** | **OPEN** | C-00, C-01 | Inference/evaluation inputs and output schemas; evaluator independence; decision states; policy authorization/rejection/defer behavior; execution result/error semantics. The motor FSM is an example, not the general contract. |
| **P0 C-03** | QRA event admission and activation — **QRA** | **OPEN** | C-00, C-01, C-02 | Units/ranges for score, urgency, congestion, thresholds; arithmetic and update timing; critical-event behavior; invalid/stale events; propagation/attenuation bounds and cycle policy. RTL implements only a subset. |
| **P0 C-04** | Existing local request/acknowledge and credit-split boundary — **QRA + PE** | **VERIFIED_BOUNDED** | C-00, C-03 | Preserve current four-phase sequence and 32-cycle divider as prototype behavior. Payload association/stability, reset during transfer, cancellation, timeout, invalid-input errors, and completion-vs-transport acknowledgment are not frozen. Formal claims remain limited to `docs/FORMAL_VERIFICATION_PLAN.md` and the configured tasks. |
| **P0 C-05** | PE dispatch, context ownership, and lifecycle — **PE** | **OPEN** | C-00, C-04 | Logical-node scheduling and fairness; context/state ownership; switch/suspend/resume/reset/migration semantics; persistence of event history; `node_id` range and identity across tiles/units. No scheduler or context-memory interface is established by the current tag. |
| **P1 C-06** | Unified execution profile and resource dispatch — **Architecture / System Integration** | **OPEN** | C-02, C-03, C-05 | Required general-purpose baseline, interfaces to conventional/graphics/AI/event resources, boot/privilege boundary, dispatch/completion semantics, and which capabilities are optional. Preserve one general-purpose ACC unit; no separate processor-product split. |
| **P1 C-07** | Memory ordering, persistence, and protection — **PE + Platform Architecture** | **OPEN** | C-00, C-01, C-05 | Address spaces, ordering/coherence, DMA, tile-local state vs caches/RAM/SSD, checkpoint atomicity, access control, and failure behavior. `ContextStore` is not a hardware memory contract. |
| **P1 C-08** | Cross-unit message and routing — **QRA + System Integration** | **PROPOSED** | C-00, C-04, C-05, C-07 | Envelope and protocol versions; source/destination; ordering/delivery; backpressure; retry/duplicate handling; timeout, reset, membership, partial failure, integrity, and topology. Future architecture lists desired fields but not a wire contract. |
| **P1 C-09** | Distributed termination and credit — **QRA + System Integration** | **OPEN** | C-04, C-08 | Global invariant over active/queued/in-flight work; credit transfer/conservation; work injection during detection; retry/lost-ack/failure/reset behavior; participant boundary and proof assumptions. Existing tracker centrally scans local states. |
| **P2 C-10** | Contract capability discovery and cross-generation compatibility — **Architecture / System Integration** | **OPEN** | C-00 through C-09 | Registry governance; capability identifiers; supported-version matrix; context/message migration; fallback and deprecation/support lifetime. Versioning principles in §5 are established here; concrete schemas/profiles are not. |
| **P2 C-11** | Security, safety, and reliability boundary — **Platform Security + DCR/CP/QRA owners** | **OPEN** | C-00, C-01, C-02, C-03, C-05, C-07, C-08 | Threat model/trust domains; privilege and tenant isolation; key/boot/update lifecycle; privacy/retention; overload/collision/malformed traffic behavior; assurance and recovery requirements. No complete implementation is claimed. |
| **P2 C-12** | Architectural observability and evidence reporting — **Architecture / System Integration** | **OPEN** | C-00 through C-11 | Stable status/result telemetry; privacy/access rules; error and performance metrics; trace identity; reproducibility metadata; distinction between implementation, bounded verification, simulation, synthesis estimate, and measurement. |

Priority is sequencing guidance, not a commitment to implement all contracts
in one phase. `DEFERRED` is reserved for a decision explicitly taken to keep a
topic outside a named phase; no listed contract is marked `DEFERRED` merely
because it is difficult or lacks an implementation.

## 7. Existing behavior and evidence boundaries

The following are references to existing behavior, not new requirements or
claims that broader contracts are complete:

- The QRA RTL contains a Q8.8 threshold/urgency path, a token Bloom filter,
  synchronized four-phase request/acknowledge logic, and iterative credit
  splitting (`hardware/qra_node_unit.sv`). Its exact behavior is revision
  specific.
- The FPGA top-level is a parameterized array of QRA node units with
  registered inputs/outputs (`hardware/fpga/acc_fpga_top.sv`). It is not a
  complete general-purpose ACC unit or a multi-unit interconnect.
- The software `ContextStore` is an in-memory versioned snapshot/replay
  primitive (`src/context_management.py`). The `ExactTokenLedger` is an
  in-memory set requiring explicit epoch clearing
  (`src/distributed_control.py`).
- Formal tasks and CI are evidence only for their exact assumptions, bounds,
  values, tool versions, and run result. A configured workflow alone does not
  establish that a run passed.
- Synthetic benchmark outputs, logical operation counts, and synthesis timing
  proxies are not field results, hardware energy measurements, or timing
  closure (`README.md`; `hardware/reports/README.md`).

## 8. Reconciliation notes and known inconsistencies

These items are recorded so later contract work resolves them deliberately.
This registry does not change the existing source or documents.

1. **Cycle suppression wording:** `docs/ACC_Formal_Model_and_Math.md` describes
   cycles as strictly suppressed while also identifying Bloom filtering as
   probabilistic. A false positive can reject a distinct event, and the
   current hardware filter tracks only its active `(node_id, epoch)` tuple.
   The exact guarantee, context-switch lifetime, and safety-critical policy
   remain OPEN under C-00/C-03/C-05.
2. **Quiescence invariant scope:** The formal-math target invariant mentions
   returned credit and empty queues; the future architecture correctly
   requires accounting for active work, in-flight traffic, retries, and
   failures. Treat the mathematical expression as a proposed simplified
   target, not a complete multi-unit invariant (C-08/C-09).
3. **Termination tracker wording:** `DistributedTerminationTracker` is
   described as operating “without a central scan,” but
   `globally_quiescent()` iterates through all node states
   (`src/distributed_control.py`). Its current implementation is a local
   accounting model, not a distributed protocol (C-09).
4. **PE, node, and capacity terminology:** the formal-math document describes
   a `qra_node_unit` with a default 10-bit `node_id`, while the FPGA wrapper
   instantiates a configurable array and sets ID width from `NODE_COUNT`.
   The default tag width is not proof of a scheduler or 1,024 persistent
   contexts; the glossary and C-05/C-06 must govern those claims.
5. **DCR ordering vs append-only history:** the formal model calls the log
   append-only and ordered by valid time, while software examples sort
   observations by event time and the future architecture leaves concurrent
   ordering open. A future DCR contract must distinguish immutable arrival
   records from chronological query/order views and define tie handling
   (C-01).
6. **Verification-plan status:** `docs/FORMAL_VERIFICATION_PLAN.md` contains
   a statement that the remaining-work audit was absent when it was written.
   That statement is historical and needs a later documentation refresh; it
   does not affect the authority of the actual formal task definitions.

## 9. Contract-freeze acceptance

The registry is considered ready for a later contract-specification phase
when:

1. Each P0 contract has an owner, stable ID/version, required fields and
   operations, units/ranges, error behavior, and explicitly listed decisions.
2. Existing local QRA/PE behavior is documented as implemented or bounded
   evidence without expanding its guarantee or changing the component.
3. No `OPEN` or `PROPOSED` behavior is presented as implemented; unsupported
   versions and required unknown capabilities have explicit rejection
   semantics.
4. DCR, CP, QRA, and PE ownership stays separate, and cross-cutting
   responsibilities have named owners rather than being silently assigned
   to an existing component.
5. The single general-purpose ACC target and scalable multi-unit
   configurations remain compatible architectural goals.
6. Dependencies are resolved in order: common identities/types precede
   component interfaces; message delivery and failure semantics precede
   global termination; context identity and memory rules precede migration
   guarantees.

This document establishes the registry framework and prioritizes the work;
it does not claim that all indexed contracts are frozen or that any proposed
system-level capability is implemented.
