// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0

`timescale 1ns/1ps

module tb_acc_fpga_top;
    logic clk = 1'b0;
    logic rst_n = 1'b0;
    logic [1:0] req_in = '0;
    logic [1:0] ack_out;
    logic [1:0] req_out;
    logic [1:0] ack_in = '0;
    logic [1:0] node_id = 2'b10;
    logic [1:0] node_id_out;
    logic [31:0] urgency_q8_8 = '0;
    logic [31:0] rho_local_q8_8 = '0;
    logic [31:0] event_score_q8_8 = '0;
    logic [31:0] threshold_q8_8;
    logic [1:0] event_accepted;
    logic [1:0] event_valid = '0;
    logic [63:0] event_token = '0;
    logic [31:0] event_epoch = '0;
    logic [1:0] token_duplicate;
    logic [1:0] token_accepted;
    logic [1:0] split_valid = '0;
    logic [63:0] credit_in_q16_16 = '0;
    logic [15:0] neighbor_count = '0;
    logic [15:0] neighbor_index = '0;
    logic [1:0] credit_valid;
    logic [63:0] credit_out_q16_16;
    logic [1:0] is_quiescent;

    always #5 clk = ~clk;

    acc_fpga_top #(.NODE_COUNT(2)) dut (.*);

    initial begin
        repeat (3) @(posedge clk);
        rst_n = 1'b1;
        repeat (3) @(posedge clk);
        #1;
        if (is_quiescent !== 2'b11)
            $fatal(1, "both replicated nodes must start quiescent");

        urgency_q8_8[31:16] = 16'h00C0;
        event_score_q8_8[31:16] = 16'h0080;
        repeat (2) @(posedge clk);
        #1;
        if (!event_accepted[1] || threshold_q8_8[31:16] !== 16'h0080)
            $fatal(1, "registered QRA data path did not evaluate node 1");

        req_in[1] = 1'b1;
        wait (ack_out[1]);
        if (node_id_out[1] !== 1'b1 || ack_out[0])
            $fatal(1, "request/context was not isolated to the selected node");
        req_in[1] = 1'b0;
        wait (!ack_out[1]);
        repeat (3) @(posedge clk);

        $display("PASS: FPGA wrapper reset release, array scaling, I/O registers, and node isolation");
        $finish;
    end
endmodule
