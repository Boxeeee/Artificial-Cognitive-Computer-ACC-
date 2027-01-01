# ACC Future Hardware Architecture

**Status:** Architectural vision and engineering specification; proposed
hardware capabilities in this document are not implemented unless explicitly
identified as current evidence.

**Scope:** Long-term direction for a general-purpose Artificial Cognitive
Computer (ACC). This document does not authorize or describe an implementation
change to the existing RTL, Python proof of concept, or tests.

## 1. Vision and design intent

ACC is intended to be a general-purpose computing architecture organized
around context, events, and selective activation. It is not merely a GPU
replacement, a neural-network accelerator, or a specialized inference
coprocessor. A complete ACC system should be able to host ordinary control and
integer workloads, data-parallel and graphics workloads, AI workloads, and
event-driven cognitive workloads on one coherent hardware platform. The
architecture should let software select suitable execution styles without
requiring separate, unrelated processor products for each class.

**QRA (Quiescent Reactive Architecture)** is foundational to the design:
work that has no reason to run should be able to remain quiescent, while a
relevant event can activate the appropriate local resources. QRA is an
execution and activity-management principle, not a substitute for a complete
instruction set, operating system, or correctness model. The future design
must preserve conventional general-purpose programmability alongside
selective event-driven operation.

The intended product is a unified ACC hardware unit, with execution resources
for general computation, graphics/data-parallel work, and AI, coordinated by
the ACC architectural concepts and shared memory and communication services.
Multiple such units should be connectable into larger systems. Programs,
data, and architectural contracts should remain usable across processor
generations wherever the declared compatibility profile permits.

The design is evolutionary. Existing component responsibilities are
preserved:

| Component | Established responsibility |
|---|---|
| **DCR — Dynamic Cognitive Representation** | Represents entities, state, observations, typed relationships, provenance, and temporal context. |
| **CP — Cognitive Processing** | Separates inference, independent evaluation, decision, and policy-controlled execution. |
| **QRA — Quiescent Reactive Architecture** | Selectively wakes relevant work and supports return to low-activity/quiescent operation. |
| **PE — Physical Execution** | Maps logical work and node contexts onto physical execution resources. |
| **ContextStore** | Provides software-side versioned context snapshots and pending-event replay. |
| **ExactTokenLedger** | Provides exact software-side `(epoch, token)` deduplication for critical events. |

These components must not be collapsed into interchangeable functions or
redefined by a hardware mapping. Hardware implementations may add interfaces
and acceleration, but must preserve these responsibilities and their
observable contracts.

## 2. Evidence and maturity labels

The labels below apply throughout this document:

- **Implemented/verified:** Present in repository software or RTL and covered
  by the tests, simulations, synthesis, or bounded formal tasks described in
  the repository. This label is narrow: it does not imply a fabricated chip,
  production readiness, or validation beyond the stated evidence.
- **Proposed:** A target architectural capability or integration direction
  that still needs implementation and verification.
- **Open:** A choice that needs research, measurement, or an explicit
  architecture decision before it can be specified as a requirement.

### 2.1 Current evidence boundary

The repository includes a Python proof of concept and simulations, selected
SystemVerilog RTL, testbenches, synthesis reports, and a bounded formal
verification harness. The RTL includes a QRA node unit with threshold
evaluation, tagged node context, probabilistic token filtering, a four-phase
request/acknowledge handshake, and iterative credit splitting. The documented
Xilinx-7 synthesis report is a resource/logic-depth report; its timing figure
is a proxy, not placement-and-routing timing closure. Formal results apply
only to the listed properties, assumptions, input cases, and bounds.

No complete general-purpose ACC processor, integrated graphics/AI execution
unit, production memory subsystem, multi-unit interconnect, production
distributed-quiescence protocol, ASIC/FPGA board, fabricated silicon, or
calibrated hardware power/performance result is claimed here. Software
benchmark operation counts and energy models are not hardware instructions,
measurements, or predictions of a commercial processor.

## 3. Proposed unified unit architecture

The following is a logical organization, not a finalized floorplan or a
claim that the blocks exist in hardware:

1. **Architectural control and dispatch** accepts work, tracks architectural
   context, and routes conventional instructions, bulk data work, and
   event-driven work to eligible resources.
2. **General-purpose execution resources** provide the baseline for
   sequential control, integer operations, address generation, system
   services, and scalar code. They are necessary to make ACC a general-purpose
   architecture rather than an accelerator-only device.
3. **Parallel/graphics resources** serve vector, matrix, raster, and other
   throughput-oriented operations where software or a compiler can expose
   parallelism. Their exact organization and programming model remain open.
4. **AI-oriented resources** accelerate supported dense, sparse, or
   low-precision operations when useful. They must be optional execution
   targets, not a requirement that every program be expressed as a neural
   network.
5. **QRA event and activation control** evaluates the configured relevance,
   urgency, threshold, and activity conditions; it gates or schedules local
   work without changing DCR, CP, or PE responsibilities.
6. **Memory and interconnect interfaces** move instructions, data, context,
   events, and completion information among resources and attached memory.
7. **Security, observability, and power control** enforce isolation and
   report architecturally meaningful state without exposing one tenant's
   private context to another.

The units may be integrated on one die or across chiplets/packages. The
architecture should describe behavior and interface contracts independently
of a particular physical partition. A software-visible operation should have
defined ordering, exceptions, and completion semantics regardless of whether
it executes on a scalar, graphics, AI, or event-oriented resource.

**Open engineering decisions:** instruction-set relationship to existing
general-purpose ISAs; privileged architecture and boot model; execution
resource balance; graphics API support; AI operation set and numeric formats;
coherency scope; and monolithic versus chiplet partitioning. These decisions
require workload characterization, prototype measurements, and ecosystem
analysis rather than assumptions in this vision document.

## 4. Execution engine and QRA operation

### 4.1 Execution model

The proposed execution engine combines conventional instruction-driven
execution with event-driven activation. Conventional programs need predictable
control flow, memory ordering, exceptions, and preemption. QRA-managed work
adds event intake, relevance evaluation, bounded propagation, duplicate
handling, and an explicit path back to quiescence. Event-driven mode must not
silently weaken the semantics of conventional execution.

Logical work should carry sufficient identity and context to route it to a PE
or other eligible resource. A PE may time-multiplex multiple logical node
contexts, as the current RTL interface anticipates with `node_id`; that does
not mean those virtual contexts execute simultaneously. Scheduler policy,
fairness, deadline handling, backpressure, cancellation, and resource
preemption are proposed responsibilities of the eventual system
architecture and remain unspecified at this stage.

QRA thresholds and event scores need architecturally defined units, widths,
rounding, saturation, update rules, and urgency behavior. Safety-critical
events must not be lost merely because a congestion-damping policy suppresses
ordinary activity. The current RTL has a threshold/urgency path, but its
presence does not settle system-wide safety policy or prove a production
event scheduler.

Cycle control should combine bounded propagation or explicit visited-event
tracking with defined event identity and epoch lifetime. A Bloom filter may
be a fast, probabilistic screening structure; it cannot by itself promise
exact-once handling. Where exact suppression is required, the software
`ExactTokenLedger` remains the reference software primitive. A hardware
equivalent, if needed, requires an explicit capacity, overflow, replay,
reset, and persistence contract.

### 4.2 Quiescence: four distinct claims

ACC documents several related mechanisms that must not be conflated:

1. **Existing software accounting:** the benchmark that compares returned
   event credit with initial credit uses centralized accounting. It is not a
   production distributed termination protocol.
2. **Actor simulation:** the asynchronous actor-based experiment is a
   simulation of distributed behavior. It is evidence about that model and
   its assumptions, not proof of hardware behavior.
3. **Local activity tracking:** `DistributedTerminationTracker` records
   modeled per-node active events, in-flight messages, queue depth, and held
   credit in software. It is a local-state/accounting primitive, not a
   network-wide hardware protocol.
4. **Future production hardware protocol:** a multi-unit ACC system will need
   a protocol that accounts for active computation, queued work, in-flight
   traffic, retries, failures, and credit or equivalent termination state
   across independent units. No such production distributed-quiescence
   protocol is claimed as implemented.

The RTL's local `is_quiescent` state and credit divider exercise selected
hardware mechanisms; they do not establish global distributed termination.
An empty local queue is not sufficient evidence of global quiescence. A future
protocol must define how work injection, message transmission, acknowledgments,
fault recovery, and system reset interact with the global termination
condition.

**Open decisions:** protocol family and proof model; whether credit is the
sole accounting mechanism; overflow and epoch-wrap behavior; failure
detector assumptions; recovery after lost or duplicated messages; and
acceptable latency/area/energy overhead.

## 5. Memory hierarchy, RAM, and SSD interaction

The future architecture requires an explicit memory hierarchy, but does not
prescribe a particular memory technology:

- **Registers and execution-local storage** hold operands and transient
  in-flight execution state.
- **On-unit caches/buffers** may retain instructions, ordinary data, event
  queues, and frequently accessed context. Coherence, inclusion, replacement,
  and persistence rules remain to be specified.
- **Tile-local state memory** is the proposed home for PE-selected node
  state and frequently used context. SRAM, MRAM, ReRAM, or another technology
  are candidates, not an implemented ACC memory. The current RTL does not
  implement a backing-memory controller or a complete save/restore path.
- **System RAM** is the conventional volatile working-memory tier for
  programs, large active datasets, operating-system state, and contexts not
  resident close to execution. The memory model must define address spaces,
  ordering, protection, allocation, and DMA behavior.
- **SSD/storage** is a persistent software-managed tier for boot images,
  applications, checkpoints, logs, datasets, and cold context. SSD is not
  treated as an extension of coherent RAM, nor as a direct replacement for
  tile-local state memory. Software and the storage stack control transfers
  through explicit I/O, paging, checkpoint, or staging mechanisms.

A proposed data path is: local execution accesses near memory first; misses
and larger working sets go through the memory controller to RAM; explicitly
managed persistence and cold data move between RAM and SSD through system
software. Context snapshots may be staged to RAM or storage by software, with
integrity and version metadata, then restored into local memory before
execution resumes. This flow is a design direction, not an existing
automated memory migration feature.

ContextStore is a software snapshot/replay facility. It must not be described
as a hardware cache, storage controller, or durable transactional database.
Likewise, DCR's observation history should retain its semantic role and not
be equated with the processor's cache hierarchy. The hardware should provide
reliable storage primitives and metadata pathways without redefining those
software components.

**Open decisions:** physical memory technologies and endurance; cache
coherence and sharing domain; memory consistency model; protection granularity;
context placement/migration policy; persistent-memory use, if any; SSD I/O
format; checkpoint atomicity; and latency/energy trade-offs. These require
workload, technology, reliability, and software-stack evaluation.

## 6. DCR data integrity and history

DCR must continue to represent both when an observation was valid in the
modeled world and when the system recorded it. The architectural data model
should retain dual-time records (`t_valid` and `t_record`), provenance, and
confidence where available. New observations should be appended to an
observation history rather than silently overwriting prior evidence.

Large or otherwise suspicious disagreements with trusted state should be
marked and quarantined from active-state updates until resolved by the
applicable policy. A quarantine record must retain the observation and its
provenance so later evaluation can inspect it. This behavior is consistent
with DCR's role; it must not be moved into QRA, CP, or the PE as a substitute
for DCR semantics.

The repository's Python proof-of-concept includes event and record timestamps,
an in-memory history list, and a conflict flag that prevents a flagged sample
from replacing the active value. This is limited software evidence: it does
not establish durable, tamper-evident, globally ordered, or hardware-backed
append-only storage. Formal DCR semantics and current repository descriptions
also state dual-time history and conflict quarantine as architectural
properties. Production guarantees, ordering under concurrent writers, and
durability are future engineering work.

**Open decisions:** canonical time source and clock domains; out-of-order
observation policy; conflict thresholds and policy ownership; history
retention/compaction; provenance authentication; durable commit semantics;
and behavior when local storage is full or unavailable.

## 7. Multi-ACC scaling and communication

Multiple ACC units should scale capacity by exchanging work and data through
a versioned fabric or interconnect. The topology could be on-package,
board-level, or cluster-level; this document does not choose one. The
communication model must distinguish ordinary memory traffic from typed
events, control messages, context movement, and termination/accounting
traffic.

A unit-to-unit message should identify its protocol version, source and
destination context, event/token identity when applicable, epoch, payload
length, integrity information, and required ordering or completion behavior.
Backpressure must be explicit. Delivery, retry, duplicate suppression,
timeout, reset, and partial-failure semantics must be defined before an
interconnect can claim reliable distributed execution.

QRA should allow work to remain local when a local PE and data are sufficient,
and wake or route to another unit only where the architecture's policy and
resource mapping require it. This is a proposed objective, not a verified
locality or energy result. DCR retains its representation responsibilities;
CP retains inference/evaluation/decision/policy separation; QRA retains
selective activation; PE retains physical mapping. Communication must carry
these contracts, not redesign them.

Scaling adds independent failure, skew, congestion, ordering, and security
domains. Global quiescence and coordinated context migration require a
system-level protocol; local handshakes or simulation-level completion do
not establish those guarantees.

**Open decisions:** topology and routing; coherence versus explicit
communication; message ordering; congestion control and QoS; discovery and
membership; fault containment; clock/reset domains; and distributed
termination. Selection should follow multi-unit prototypes and measured
workloads.

## 8. Software model and cross-generation compatibility

ACC software should be able to target the unified unit through a stable
architectural contract. The exact ABI, instruction encoding, compiler
toolchain, operating-system interfaces, graphics APIs, and runtime are
undecided. A future programming environment should expose ordinary
general-purpose execution and explicit ways to express data-parallel and
event-driven work. It should not require application authors to depend on
physical node placement or undocumented thresholds.

QRA, DCR, CP, and PE interfaces must have explicit, independently versioned
contracts. Versioning must cover at least data layout, operation semantics,
required/optional fields, error behavior, and compatibility expectations.
The interface registry should include:

- major/minor or equivalent versions for each interface and its wire/storage
  schema;
- capability discovery, so software can determine supported features rather
  than infer them from a processor-generation number;
- defined backward-compatibility and deprecation rules;
- translation or migration rules when a newer unit consumes older context,
  event, or instruction metadata;
- explicit rejection behavior for unsupported incompatible versions; and
- conformance tests shared across implementations and processor generations.

Processor generations may change pipelines, memory technology, physical
partitioning, or supported accelerators while preserving compatible
architectural behavior. Compatibility must not mean that every generation
has identical performance or every optional capability. Software should be
able to fall back to general-purpose execution when an optional execution
resource or feature is unavailable.

**Open decisions:** interface ownership and governance; ABI/ISA strategy;
schema encoding; version-negotiation protocol; binary compatibility promise;
legacy support lifetime; and the boundary between portable guarantees and
implementation-specific capabilities.

## 9. Security, safety, and reliability

Security is a required architectural property, not an assumed benefit of
event-driven execution. The proposed system should provide privilege
separation, process and tenant isolation, memory protection, authenticated
firmware/boot, access control for device and interconnect operations, and
controlled debug/diagnostic access. Multi-unit deployments need authenticated
and integrity-protected communication appropriate to their trust boundary.

DCR provenance and history may contain sensitive or safety-relevant
information. Access control, retention, export, erasure, and audit policy
must be specified without turning an append-only observation history into an
unbounded disclosure channel. Context snapshots and SSD checkpoints require
integrity protection and access control. Protection must cover DMA and
accelerator paths, not only scalar CPU accesses.

QRA suppression, token filters, and distributed termination must have
explicit safety behavior under overload, token collision, stale epochs,
malformed traffic, resets, and partial failure. Probabilistic filtering must
not be represented as exact deduplication. Safety-critical action execution
must preserve CP's separation of inference, evaluation, decision, and
policy-controlled execution; hardware acceleration must not bypass the
policy gate.

**Current status:** The repository has selected software checks and RTL
mechanisms, but no complete hardware security architecture, threat model,
secure boot implementation, isolation proof, side-channel analysis, or
multi-unit security verification is claimed.

**Open decisions:** threat model and trust boundaries; key lifecycle;
secure update and recovery; isolation granularity; side-channel controls;
fault handling; safety certification targets; privacy and retention policy;
and assurance responsibilities across software and hardware.

## 10. Hardware development stages and evidence gates

Development should proceed in stages. Progression requires evidence for the
stage's claims; a simulation result must not be presented as silicon
validation.

| Stage | Work and exit evidence |
|---|---|
| **0 — Architecture and contracts** | Resolve system boundaries, define versioned QRA/DCR/CP/PE interfaces, data and memory semantics, threat model, workloads, and measurable requirements. Record unresolved choices rather than silently fixing them. |
| **1 — Executable models** | Extend software models and reference tests for ordering, context lifecycle, event identity, overload, and failure cases. Keep accounting, actor simulation, local activity tracking, and global protocol claims separately labeled. |
| **2 — RTL blocks and integration** | Implement only against approved contracts; add directed/randomized tests, assertions, reset/overflow/replay coverage, and interface conformance checks. Establish synthesis baselines and resource constraints. |
| **3 — FPGA prototype** | Integrate a complete enough system to exercise software boot, memory interfaces, real workloads, multiple execution modes, and multi-unit communication if in scope. Report board configuration, measured timing, power, and limitations. |
| **4 — Physical-design evaluation** | Run target-specific place-and-route, timing closure, power analysis, and design-rule checks. Clearly separate estimates from board measurements and calibrated results. |
| **5 — Silicon and system validation** | Fabricate only after architecture and verification gates are met. Validate bring-up, compatibility, security, reliability, workload performance, and power using documented methods and calibrated equipment. |
| **6 — Generation evolution** | Maintain interface conformance and migration tests across old/new units; publish capability and compatibility matrices and a support/deprecation policy. |

No stage after the currently documented RTL/simulation/synthesis work is
claimed complete by this document. The sequence is a proposed engineering
roadmap, not an implementation commitment or delivery schedule.

## 11. Research questions and decision register

The following are intentionally open and should be resolved using
representative workloads, formal reasoning, implementation prototypes, and
measured physical results:

- What is the minimum general-purpose execution and privileged architecture
  needed for independent software usability?
- Which graphics and AI execution capabilities belong in the baseline unit,
  and which should be optional?
- What QRA event semantics and observability can remain stable across
  implementations while allowing threshold and scheduler innovation?
- Which DCR history guarantees are required for ordering, durability,
  provenance, and concurrent updates?
- How should tile-local state, caches, system RAM, and SSD-managed data
  interact without conflating context snapshots with hardware coherence?
- Which interconnect and termination protocol provide acceptable scale,
  fault behavior, cost, and energy?
- What compatibility promise is feasible for binaries, interfaces, schemas,
  and persisted contexts across generations?
- What security, safety, privacy, and certification requirements govern
  system deployment?
- Which PPA, latency, throughput, idle-power, wakeup, and reliability
  measurements are required for each proposed claim?

## 12. Summary of claim boundaries

**Implemented/verified in limited form:** selected software primitives and
simulations; selected QRA-oriented RTL mechanisms; testbench and bounded
formal evidence for listed properties; and synthesis estimates. Each result
is bounded by its artifact and validation method.

**Proposed for future hardware:** a unified general-purpose ACC unit;
integrated general, graphics, AI, and event-driven execution; a complete
memory hierarchy and RAM/SSD software path; production multi-ACC
communication and distributed quiescence; hardware security architecture;
and cross-generation compatibility.

**Still requiring research:** ISA and system-software contracts, execution
resource balance, memory/coherency design, physical technologies, interconnect
and termination protocols, security/safety requirements, version governance,
and measured implementation trade-offs.

The ACC vision is a scalable, general-purpose architecture with QRA at its
foundation. Delivering that vision requires extending and validating the
existing components while preserving their established responsibilities;
it must not be inferred from the current proof of concept or selected RTL
alone.
