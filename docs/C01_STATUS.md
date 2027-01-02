# C-01 implementation status

Code: `src/core.py`, `src/context_management.py`. Tests: `tests/test_c01.py`. Nothing is formally verified.

| Rule | Status | Limit |
|---|---|---|
| C01-MEM-001 | PARTIAL | in memory; read-only view, not durable |
| C01-MEM-002 | PARTIAL | current state references its event; no own test |
| C01-MEM-003 | IMPLEMENTED | fixed configuration, single process |
| C01-MEM-004 | IMPLEMENTED | stored with each record |
| C01-CTX-001 | PARTIAL | no approval policy |
| C01-CTX-002 | IMPLEMENTED | all versions kept, unbounded |
| C01-CTX-003 | IMPLEMENTED | save checks the base version |
| C01-CTX-004 | PARTIAL | lost on restart |
| C01-CTX-005 | PARTIAL | de-duplication needs event_id; not crash safe |
| C01-CNF-001 | IMPLEMENTED | high-side threshold only |
| C01-CNF-002 | IMPLEMENTED |  |
| C01-CNF-003 | IMPLEMENTED | conflict candidates only, see gap below |
| C01-CNF-004 | IMPLEMENTED |  |
| C01-CNF-005 | PARTIAL | tested in test_core.py under C00-EPI-006 |
| C01-CNF-006 | IMPLEMENTED |  |
| C01-CNF-007 | IMPLEMENTED |  |

## Known gap
An untrusted reading within tolerance, or an untrusted Missing report, still replaces a trusted current value and turns the status to UNKNOWN. C-01 0.1.0 does not cover this.
