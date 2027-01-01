# ACC Gap Analysis - Phase 1

**Baseline:** `stable-baseline-v3.3.0`
**Date:** 2027-01-01
**Status:** Baseline assessment; not a hardware or field-performance claim.

## Preserved architecture

The implementation preserves DCR, CP, QRA, and PE boundaries. DCR retains
dual-time observations and append-only history. CP separates motor inference
and policy-controlled actions. QRA provides selective thresholded wake-up.
The PE mapping uses a time-multiplexed clock-gated SystemVerilog node and
tagged virtual-node context.

## Strengths observed

- 16 deterministic Python tests passed on the baseline.
- Rejected, late, and quarantined observations are retained without
  overwriting newer valid state.
- Distributed credit conservation is implemented in the RTL divider and
  exercised in a testbench.
- Epoch-based duplicate suppression and context-isolated Bloom state are
  present in the RTL.
- NASA C-MAPSS loading clearly distinguishes real local data from synthetic
  fallback data.
- FPGA and ASIC reports distinguish synthesis estimates from measurements.

## Critical gaps

1. **Memory and context switching:** no general save/restore API for node
   snapshots, temporary state, event journals, or context handoff.
2. **Distributed quiescence:** the software benchmark is central accounting;
   it does not expose independent local active/in-flight state or race tests.
3. **Duplicate prevention:** Bloom filtering is probabilistic and epoch-only;
   the repository has no exact deduplication ledger or explicit false-positive
   policy for critical events.
4. **RTL verification:** reset, overflow, replay, and full four-phase corner
   cases need broader assertions and test coverage.
5. **Formal verification:** no checked-in formal property runner or SVA proof
   harness is present.
6. **Benchmarking:** existing studies include useful cases, but ablation,
   node-count scaling, stress, and fault/retry studies are not exposed as one
   reproducible suite.
7. **Hardware evidence:** synthesis is present; actual FPGA place-and-route,
   calibrated power, and board measurements remain prerequisites.

## Implemented in the next phase

- Versioned node-context snapshots with short-term and long-term separation.
- Event journal capture and replay at suspend/resume boundaries.
- Probabilistic and exact deduplication policy with measured false-positive
  formulas.
- Local distributed-control state tracking active work, in-flight messages,
  queues, and credit conservation.
- Additional unit and integration tests for context, replay, race, and exact
  duplicate behavior.

## Residual requirements

FPGA implementation, calibrated power, formal tools, real NASA C-MAPSS/telemetry
data, and board-level measurements cannot be claimed by source inspection or
software simulation. Each remains a documented hardware or external-data
deliverable.
