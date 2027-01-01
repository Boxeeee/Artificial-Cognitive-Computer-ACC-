# Changelog

## 2027-01-01 - Development Phase 1-3

### Added
- Stable baseline tag: `stable-baseline-v3.3.0`.
- `docs/GAP_ANALYSIS_V3_4.md` with baseline strengths, critical gaps, and
  residual hardware/data requirements.
- Thread-safe versioned `ContextStore` snapshots.
- Pending-event journal replay and node-context isolation.
- Exact epoch/token ledger for critical-event deduplication.
- Bloom false-positive probability calculation.
- Distributed local active/in-flight/queue credit tracker.
- Synthetic node-count scalability and ablation study entry point.
- Formal verification property plan.

### Tests
- Python suite expanded from 16 to 22 baseline tests.
- Icarus node-unit and threshold-gate testbenches pass.
- Yosys four-node FPGA synthesis run passes locally.

### Clarified
- Bloom filtering remains probabilistic; exact ledger use is required for
  guarantees that a critical event executes exactly once.
- RTL credit conservation and synthesis reports are not FPGA measurements.
