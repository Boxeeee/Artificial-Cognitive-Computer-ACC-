# ACC Formal Verification Plan

The repository does not claim that formal verification has completed unless an
actual formal tool runs the properties.

## SystemVerilog properties

The formal interface should prove:

1. `rst_n == 0` forces `handshake_state == QUIESCENT`, `req_out == 0`,
   `ack_out == 0`, and `credit_valid == 0`.
2. A duplicate token cannot assert `token_accepted`.
3. `split_valid && neighbor_count != 0` remains active for exactly 32 divider
   cycles before `credit_valid` and `req_out` assert.
4. `req_out` cannot assert until a valid credit divider result is available.
5. Once `req_out` asserts, `ack_in` must be followed by `req_out` dropping
   before `ack_out` returns high.
6. `ack_out` remains low until the incoming request is withdrawn in the
   completion path.
7. The restoring divider preserves `credit_out` sum for
   `neighbor_index < neighbor_count`.
8. The node reaches `QUIESCENT` after `req_in` and `ack_in` fall.

## Applicable tools

- Yosys `sat`/`smtbmc` for bounded and liveness-style state exploration.
- SymbiYosys for SVA/property execution.
- Commercial FPGA vendor formal tools for device-specific post-mapping checks.

## Current evidence

Icarus Verilog testbenches cover thresholding, node context, duplicate epochs,
the 32-cycle divider, credit conservation, and four-phase completion. Yosys
synthesizes the RTL and exports utilization estimates. Neither source proves
FPGA timing closure or formal universal properties.
