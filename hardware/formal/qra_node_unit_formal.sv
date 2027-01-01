// Copyright (c) 2026 BOX
// SPDX-License-Identifier: Apache-2.0

module qra_node_unit_formal;
    (* gclk *) logic clk;
    (* anyseq *) logic rst_n;
`ifdef FORMAL_DIVIDER
    logic req_in = 1'b1;
    logic ack_in = 1'b0;
`elsif FORMAL_DUPLICATE
    logic req_in = 1'b1;
    logic ack_in = 1'b0;
`elsif FORMAL_CREDIT_HANDSHAKE
    logic req_in = 1'b1;
    logic ack_in = 1'b0;
`elsif FORMAL_CREDIT
    logic req_in = 1'b1;
    logic ack_in = 1'b0;
`elsif FORMAL_FOUR_PHASE
    (* anyseq *) logic req_in;
    (* anyseq *) logic ack_in;
`elsif FORMAL_ACK_OUT
    (* anyseq *) logic req_in;
    logic ack_in = 1'b0;
`elsif FORMAL_QUIESCENCE
    (* anyseq *) logic req_in;
    logic ack_in = 1'b0;
`else
    (* anyseq *) logic req_in;
    (* anyseq *) logic ack_in;
`endif
    logic [9:0] node_id = '0;
    logic [15:0] urgency_q8_8 = 16'h00C0;
    logic [15:0] rho_local_q8_8 = '0;
    logic [15:0] event_score_q8_8 = '0;
`ifdef FORMAL_DUPLICATE
    logic event_valid = 1'b1;
`else
    (* anyseq *) logic event_valid;
`endif
    logic [31:0] event_token = 32'h1234ABCD;
    logic [15:0] event_epoch = 16'd4;
`ifdef FORMAL_DIVIDER
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = '0;
    logic [7:0] neighbor_count = 8'd3;
    logic [7:0] neighbor_index = '0;
`elsif FORMAL_CREDIT_HANDSHAKE
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = '0;
    logic [7:0] neighbor_count = 8'd3;
    logic [7:0] neighbor_index = '0;
`elsif FORMAL_CREDIT_N1
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = 32'hFFFFFFFF;
    logic [7:0] neighbor_count = 8'd1;
    logic [7:0] neighbor_index = '0;
`elsif FORMAL_CREDIT_N3
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = 32'hFFFFFFFE;
    logic [7:0] neighbor_count = 8'd3;
    (* anyseq *) logic [7:0] neighbor_index;
`elsif FORMAL_CREDIT_N7
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = 32'hFFFFFFFF;
    logic [7:0] neighbor_count = 8'd7;
    (* anyseq *) logic [7:0] neighbor_index;
`elsif FORMAL_CREDIT_N255
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = 32'hFFFFFFFF;
    logic [7:0] neighbor_count = 8'd255;
    (* anyseq *) logic [7:0] neighbor_index;
`elsif FORMAL_FOUR_PHASE
    logic split_valid = 1'b1;
    logic [31:0] credit_in_q16_16 = '0;
    logic [7:0] neighbor_count = 8'd3;
    logic [7:0] neighbor_index = '0;
`elsif FORMAL_ACK_OUT
    logic split_valid = 1'b0;
    logic [31:0] credit_in_q16_16 = '0;
    logic [7:0] neighbor_count = '0;
    logic [7:0] neighbor_index = '0;
`elsif FORMAL_QUIESCENCE
    logic split_valid = 1'b0;
    logic [31:0] credit_in_q16_16 = '0;
    logic [7:0] neighbor_count = '0;
    logic [7:0] neighbor_index = '0;
`else
    (* anyseq *) logic split_valid;
    (* anyseq *) logic [31:0] credit_in_q16_16;
    (* anyseq *) logic [7:0] neighbor_count;
    (* anyseq *) logic [7:0] neighbor_index;
`endif

    logic ack_out;
    logic req_out;
    logic [9:0] node_id_out;
    logic [15:0] threshold_q8_8;
    logic event_accepted;
    logic token_duplicate;
    logic token_accepted;
    logic credit_valid;
    logic [31:0] credit_out_q16_16;
    logic is_quiescent;

    qra_node_unit dut (.*);
endmodule
