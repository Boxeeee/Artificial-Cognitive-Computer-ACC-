# ACC Formal Verification Plan

The repository does not claim that formal verification has completed unless an
actual formal tool runs the properties.

## SystemVerilog properties

The executable harness is in `hardware/formal/`. Run it from any directory with
`hardware/formal/run_formal.sh`; it requires SymbiYosys (`sby`), Yosys, and
CVC5 (or CVC4). With CVC5, the runner provides the `cvc4` command name expected
by the installed Yosys-SMTBMC version. The suite runs separate bounded model
checks through 60 clock steps. A successful tool exit is not sufficient by
itself: each property task must pass, and a counterexample is a failed
property.

The harness maps the requested properties as follows:

1. `rst_n == 0` forces `handshake_state == QUIESCENT`, `req_out == 0`,
   `ack_out == 0`, and `credit_valid == 0`.
2. A duplicate token cannot assert `token_accepted`.
3. `split_valid && neighbor_count != 0` remains active for exactly 32 divider
   cycles before `credit_valid` and `req_out` assert.
4. `req_out` cannot assert until a valid credit divider result is available.
5. Once `req_out` asserts, `ack_in` must be followed by `req_out` dropping
   before `ack_out` returns high.
6. `ack_out` cannot rise before the synchronized incoming request is received;
   after rising, it remains high until the synchronized `req_in` withdrawal,
   then falls as the node enters `QUIESCENT`.
7. The restoring divider preserves `credit_out` sum for
   `neighbor_index < neighbor_count`.
8. The node returns to `QUIESCENT` in the bounded completion path after
   `req_in` and `ack_in` fall.

Property 4 applies to credit-split forwarding: ordinary event forwarding does
not use the credit divider and therefore does not require `credit_valid`.
Property 7 is checked as the exact quotient/remainder identity
`quotient * neighbor_count + remainder == credit_in`, implemented in the
monitor as shift-add, plus the selected-neighbor output. This identity is the
aggregate sum of the per-neighbor shares. Property 8 is bounded and
conditional on reaching the completion state; it is not an unbounded liveness
claim for an environment that may withhold a handshake forever.

Property 6 follows the four-phase protocol implemented by the RTL and existing
simulation testbench: the request initiator holds `req_in` until observing
`ack_out`, then withdraws it; the node holds `ack_out` until the synchronized
withdrawal arrives. Property 5 ensures `req_out` falls before the upstream
acknowledge rises. These conditions are mutually consistent; the earlier
wording that required `ack_out` to remain low until request withdrawal was
incorrect and did not match the existing protocol.

The bounded environment holds reset low for two clocks, then keeps it
deasserted. Request/acknowledge inputs are constrained to legal protocol
behavior for the handshake tasks. The divider-latency and credit-handshake
tasks use a fixed three-neighbor split with zero credit to isolate control
timing. Credit conservation is checked with full-width boundary values
(`0xFFFFFFFF`, and `0xFFFFFFFE` for the nonzero-remainder three-neighbor case)
for counts 1, 3, 7, and 255, across every valid selected index. It does not
establish conservation for every possible input value and divisor combination.

## Applicable tools

- Yosys-SMTBMC with SymbiYosys and CVC5 for bounded safety checks.
- SymbiYosys is used as the execution driver; the harness uses immediate
  formal assertions and assumptions rather than relying on unsupported SVA
  constructs.
- Commercial FPGA vendor formal tools for device-specific post-mapping checks.

## Current evidence

Icarus Verilog testbenches cover thresholding, node context, duplicate epochs,
the 32-cycle divider, credit conservation, and four-phase completion. A
simulation or synthesis result is not a formal proof, and neither establishes
FPGA timing closure.

Latest checked run: all 11 SBY tasks passed with Yosys 0.33, SymbiYosys 0.50,
and CVC5 1.1.2, using the 60-step bound. This verifies the listed properties
only for the task assumptions and input cases described above; it is not an
unbounded proof or evidence of FPGA/ASIC implementation.

The remaining-work audit named in the project handoff was not present in the
repository when this verification setup was prepared. This plan therefore uses
the eight properties listed above as its source of scope.
