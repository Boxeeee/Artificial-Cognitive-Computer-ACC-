# ACC C-00: Common Architectural Foundation

**Version:** 0.3.0 | **Status:** PROPOSED (pending owner review) | **Supersedes:** 0.2.0 draft

Rules have stable IDs. `[NEW]` or `[CHANGED]` marks what differs from 0.2.0. Nothing here claims implementation.

Status terms: APPROVED, PROPOSED, OPEN, DEFERRED, IMPLEMENTED, VERIFIED_BOUNDED (verified only within a stated bounded scope). Approval implies neither implementation nor verification.

## 1. Scope and principles

C-00 owns the shared meaning of identity, types, numbers, units, time, ordering, knowledge status and data exchange. Other contracts may extend it but not contradict it: C-01 DCR (context, memory), C-02 CP (decision, evaluation), C-03/04/09 QRA (admission, communication, termination), C-05/06/07 PE (execution, resources, scheduling, memory), C-10/11/12 (compatibility, security, observability).

- C00-PRN-001 Data has explicit, unambiguous meaning.
- C00-PRN-002 Logical identity is independent of physical location.
- C00-PRN-003 Incompatible types and meanings are never mixed implicitly.
- C00-PRN-004 Precision loss, overflow and invalid operations are detected and handled.
- C00-PRN-005 [CHANGED] Equivalent inputs under the same declared policies give identical results for exact types, and results within the declared error bound for approximate types. If no bound is declared, results must be identical.
- C00-PRN-006 Physical time, logical time and causal order stay distinct.
- C00-PRN-007 Components interoperate through explicit, versioned contracts.
- C00-PRN-008 Evolution never silently reinterprets existing data.
- C00-PRN-009 New types, units and capabilities can be added without breaking the foundation.
- C00-PRN-010 Correctness comes before continuity.

## 2. Identity

- C00-ID-001 An identity carries a unique ID, entity type, namespace and, where applicable, version. It stays unambiguous across units, sessions, migrations and restarts. IDs are never reused so as to collide with history.
- C00-ID-002 Migration, replication or reconnection does not create a new identity. Physical replacement is distinguishable from migration.
- C00-ID-003 Core IDs: ACC Unit (physical unit, stable across sessions), Node, Task, Context (may be shared across tasks where permitted), Event, Message, Participant, Session (new on each run or restart).
- C00-ID-004 [NEW] DCR IDs: Entity, Relation, State. A Relation references its source and target entities and a relation type. A State references an entity, a property and a validity interval.
- C00-ID-005 Event ID and Message ID are distinct. A message may carry several events; an event may travel in several messages.
- C00-ID-006 Retransmission or retry keeps the Message ID.
- C00-ID-007 A derived event gets a new Event ID and keeps provenance to its sources.
- C00-ID-008 Identity alone does not give exactly-once effects; that needs execution and effect records, durable where required.
- C00-ID-009 Identity and version are separate. Context, Task, Node and Participant versions increment on substantive definition or content change, not on migration, reconnection or ordinary execution state. Old context versions are retained by DCR policy; conflicting updates are detected; stale instructions are rejected unless explicitly permitted.
- C00-ID-010 Schema versions (message, event, task input, context) are independent of entity versions.
- C00-ID-011 Configuration versions track operational settings (node, task, session, resource, access control, capability profile).
- C00-ID-012 Hardware Revision and Firmware Version are separate from Unit ID. Supported capabilities and currently available capabilities are distinct.
- C00-ID-013 Validate uniqueness, type, version support, referential integrity and staleness or revocation.

Resource identities and lifecycle are listed in Appendix A.

## 3. Types

- C00-TYP-001 Every value has an explicit type or declared interpretation, independent of memory layout or arrival order.
- C00-TYP-002 Primitives: boolean, character, string, byte/binary, enumeration, numeric (integer, floating, fixed, decimal).
- C00-TYP-003 Composites: record, tuple, union, optional, variant. Collections: array, set, map, sequence. Ordering is explicit; unordered collections gain no order from iteration. Map keys follow declared equality.
- C00-TYP-004 User and domain types declare semantics and compatibility and never redefine common types.
- C00-TYP-005 Null, Unknown, Missing, Invalid, Unavailable and Empty are distinct. Null means deliberately no value; Missing means an expected value did not arrive.
- C00-TYP-006 Where supported, +Inf, -Inf, NaN, +0 and -0 are distinct and have explicit arithmetic, comparison, serialization and validation rules.
- C00-TYP-007 Conversions are explicit; detect information, precision, range, representation and meaning problems.
- C00-TYP-008 Text declares encoding, Unicode interpretation, comparison and normalization rules.
- C00-TYP-009 Types and schemas are versioned. Unsafe or unsupported versions are rejected.
- C00-TYP-010 Ranges, sizes, lengths and nesting have declared, validated limits.

## 4. Numbers

- C00-NUM-001 Each value or operation declares type, precision, range, rounding, unit and uncertainty where relevant.
- C00-NUM-002 Integers: signed and unsigned, multiple widths, explicit ranges. No silent wraparound.
- C00-NUM-003 Floating point declares format, range, precision, rounding, overflow, underflow, special values and invalid operations.
- C00-NUM-004 Fixed point declares width, integer/fraction split, signedness, range, rounding and overflow.
- C00-NUM-005 Decimal is distinct from binary floating point, with precision (total digits) and scale (fraction digits): 12345.6789 has precision 9, scale 4.
- C00-NUM-006 Rounding policy is explicit whenever it affects a result.
- C00-NUM-007 [CHANGED] Overflow policies: REJECT (default), SATURATE, PROMOTE (only if permitted and supported; record both types), EXPLICIT WRAP (only if declared).
- C00-NUM-008 Division by zero is rejected by default, including where the hardware format would return Inf. Record operation and context.
- C00-NUM-009 Conversions declare source, destination, range, precision, rounding and unit compatibility; important ones are recorded.
- C00-NUM-010 Comparison is exact, tolerance-based (declared tolerance only) or ordered; NaN gives an unordered result.
- C00-NUM-011 Constants declare precision, source and unit.
- C00-NUM-012 Rounding, representation and measurement errors are distinguished and propagated where required; exceeding the task limit warns, rejects or escalates.
- C00-NUM-013 Precision follows task need, hardware, resources, energy and deadline. It is never lowered silently.
- C00-NUM-014 Distributed operations agree on representation, precision, rounding, conversion, tolerance and failure handling first; otherwise use a supported alternative, redistribute, reject or ask.
- C00-NUM-015 Determinism holds within declared type, policy and operation order. Bit-identical results across hardware are not assumed. Reordering must respect the declared bound.

## 5. Units

- C00-UNT-001 Physical quantities carry explicit units (base, derived, common, declared custom). Unknown units are never guessed.
- C00-UNT-002 Incompatible dimensions are rejected without an explicit transformation.
- C00-UNT-003 Absolute quantities and differences are distinct (temperature versus temperature difference).
- C00-UNT-004 Measurements keep value, uncertainty, source and method; conversion never improves precision.
- C00-UNT-005 Custom units have explicit definitions and conversions.

## 6. Time and order

- C00-TIM-001 Physical, logical, monotonic time and duration are not interchangeable.
- C00-TIM-002 Physical time covers UTC, local time, zones, DST, resolution and uncertainty.
- C00-TIM-003 Occurrence, receipt and recording times are distinct.
- C00-TIM-004 Each unit has a local clock; record precision, uncertainty and skew; detect loss of required synchronization. Local time alone does not set causal order.
- C00-TIM-005 Preserve causal order (vector clocks or equivalent where needed). Do not invent causality. Total orders declare a tie-break and prove nothing about cause.
- C00-TIM-006 Handle concurrent, late, out-of-order, duplicate and lost events; keep source, times, causality and delivery history where available.

## 7. [NEW] Knowledge status, confidence and conflict

- C00-EPI-001 Every knowledge item is marked Observation, Hypothesis, Inference or Accepted Knowledge.
- C00-EPI-002 An inference never becomes an observation. Promotion to Accepted Knowledge is an explicit, recorded CP action.
- C00-EPI-003 Each item keeps source, provenance and validity interval.
- C00-EPI-004 Confidence is a value in [0,1] with a stated origin: declared by the source, or assessed by the receiver. The two are stored separately.
- C00-EPI-005 Source-declared confidence or urgency is untrusted input and alone never authorizes an action or removes an alarm.
- C00-EPI-006 Conflicting items are kept, linked and quarantined until resolved; nothing is overwritten or discarded.
- C00-EPI-007 Filtered or below-threshold events are still logged according to retention policy.
- C00-EPI-008 Missing data is never interpreted as a normal reading.

## 8. Data exchange

- C00-MSG-001 Exchange preserves types, meanings, bounds, precision, units, time, identity, version and provenance.
- C00-MSG-002 [CHANGED] Envelope: sender, destination, Message ID, Session ID, message type, typed payload, Event IDs, times, schema/contract version, integrity data.
- C00-MSG-003 Handle loss, duplication, delay and retry. Prevent duplicate effects where required. Timeouts fail or escalate explicitly.
- C00-MSG-004 Segmented transfers identify the payload, segments, order, gaps, duplicates and corruption; partial data is never accepted as complete.
- C00-MSG-005 Detect corruption, tampering and incompleteness where required.
- C00-MSG-006 Unsupported versions are rejected before side effects; history stays interpretable under its original schema.
- C00-MSG-007 A compatibility layer declares every transformation and changes nothing silently.

## 9. Validation

- C00-VAL-001 Before acceptance check identity, type, version, range, precision, unit, time, completeness, integrity and permission.
- C00-VAL-002 Ambiguous input is rejected, suspended or escalated, never guessed.
- C00-VAL-003 No silent loss or change of precision, units, time, schema, causality, payload or identity.
- C00-VAL-004 Failure types are distinguished. Execution success is not result correctness.
- C00-VAL-005 Results keep the required provenance: inputs and versions, conversions, numeric policies, sources, times, execution context, outcome.
- C00-VAL-006 Implementation and verification status are recorded separately with scope and evidence. Bounded verification is not an unbounded or hardware proof.

## 10. [NEW] Core profile (implement first)

Implement and test only these; everything else is DEFERRED.

| Item | Rules | Minimum test |
|---|---|---|
| Event, Session, Message IDs | ID-003, ID-005, ID-006 | a retried message causes one effect |
| Occurrence and recording time | TIM-003 | a late event does not overwrite a newer value |
| Unit on readings | UNT-001, UNT-002 | mismatched unit is rejected |
| Missing and Invalid | TYP-005, EPI-008 | missing reading raises no "normal" |
| Confidence and knowledge status | EPI-001, EPI-004, EPI-005 | declared confidence alone cannot clear an alarm |
| Conflict quarantine and logging | EPI-006, EPI-007 | nothing is lost |

## 11. Open decisions

ID encoding, generation and namespaces; version retention and migration; numeric formats, decimal encoding, rounding catalogue; uncertainty model; how assessed confidence is computed; conflict resolution policy; unit catalogue; clock synchronization, logical clock recovery, DST, tie-breaks; serialization, byte order, Unicode normalization, size limits, chunking; validation levels, error format, conformance vectors.

## Appendix A: resource identities (to move to C-05/C-07)

Resource Type, Instance and Configuration Version. Allocation ID and Allocation Version; Lease ID; Reservation ID and Reservation Version; Release ID. Usage Record ID, Usage Metrics Version, Usage Attribution ID, Attribution Method Version, Health Record ID.

Rules to carry over: reservation is not allocation; lease expiry does not erase allocation history; reuse requires confirmed release; normal, forced and failure release are distinct; owner, allocator and user may differ; read, use, modify, allocate, release and administer are separate permissions checked at operation time; usage history stays interpretable after release; health states (healthy, degraded, maintenance, partial fault, disabled, isolated) do not change the instance ID.

## Version history

| Version | Description | Status |
|---|---|---|
| 0.1.0 | Initial draft | Draft |
| 0.2.0 | Expanded revision | Draft |
| 0.3.0 | Rule IDs, DCR identities, knowledge/confidence/conflict, core profile, resource detail moved to appendix | PROPOSED |
