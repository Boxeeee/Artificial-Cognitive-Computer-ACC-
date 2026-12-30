// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0

`timescale 1ns/1ps

module tb_qra_node_unit;
    logic clk = 0;
    logic rst_n = 0;
    logic req_in = 0;
    logic ack_out;
    logic req_out;
    logic ack_in = 0;
    logic [9:0] node_id = 0;
    logic [9:0] node_id_out;
    logic [15:0] urgency_q8_8 = 0;
    logic [15:0] rho_local_q8_8 = 0;
    logic [15:0] event_score_q8_8 = 0;
    logic [15:0] threshold_q8_8;
    logic event_accepted;
    logic event_valid = 0;
    logic [31:0] event_token = 0;
    logic [15:0] event_epoch = 0;
    logic token_duplicate;
    logic token_accepted;
    logic split_valid = 0;
    logic [31:0] credit_in_q16_16 = 0;
    logic [7:0] neighbor_count = 0;
    logic [7:0] neighbor_index = 0;
    logic credit_valid;
    logic [31:0] credit_out_q16_16;
    logic is_quiescent;
    logic [31:0] credit_sum;
    integer forward_wait_cycles;
    integer i;

    always #5 clk = ~clk;

    qra_node_unit dut (.*);

    task automatic transact(input logic expect_forward);
        begin
            req_in = 1;
            if (expect_forward) begin
                forward_wait_cycles = 0;
                while (!req_out) begin
                    @(negedge clk);
                    forward_wait_cycles = forward_wait_cycles + 1;
                end
                if (ack_out)
                    $fatal(1, "incoming request was acknowledged before downstream forwarding");
                if (split_valid) begin
                    if (!credit_valid)
                        $fatal(1, "credit forwarding was not valid with the outgoing request");
                    if (forward_wait_cycles < 32)
                        $fatal(1, "credit divider did not wait for its 32-cycle result");
                end
                ack_in = 1;
                wait (!req_out);
                if (ack_out)
                    $fatal(1, "incoming acknowledge rose before the downstream acknowledge returned low");
                ack_in = 0;
            end
            wait (ack_out);
            req_in = 0;
            wait (!ack_out);
            repeat (2) @(posedge clk);
            #1;
            if (!is_quiescent || dut.gated_clk_en)
                $fatal(1, "node did not return to quiescence after the handshake");
        end
    endtask

    initial begin
        repeat (2) @(posedge clk);
        rst_n = 1;
        @(negedge clk);
        #1;
        if (!is_quiescent || dut.gated_clk_en)
            $fatal(1, "idle node was not quiescent with its clock gate disabled");

        // Noise below the base threshold is rejected.
        urgency_q8_8 = 16'h00D0;
        rho_local_q8_8 = 16'h0100;
        event_score_q8_8 = 16'h007F;
        #1;
        if (event_accepted) $fatal(1, "below-threshold noise was accepted");

        urgency_q8_8 = 16'h0080;
        event_score_q8_8 = 16'h0080;
        #1;
        if (threshold_q8_8 !== 16'h00C0 || event_accepted)
            $fatal(1, "low urgency did not receive the congestion threshold increment");

        // Critical urgency bypasses the congestion-derived threshold increment.
        urgency_q8_8 = 16'h00C0;
        rho_local_q8_8 = 16'h0100;
        event_score_q8_8 = 16'h0080;
        #1;
        if (threshold_q8_8 !== 16'h0080 || !event_accepted)
            $fatal(1, "critical urgency did not bypass the adaptive increment");

        // First token is accepted; its duplicate in the same epoch is suppressed.
        event_epoch = 16'd4;
        event_token = 32'h1234ABCD;
        event_valid = 1;
        #1;
        if (!token_accepted || token_duplicate) $fatal(1, "first token was not accepted");
        transact(1);
        #1;
        if (!token_duplicate || token_accepted) $fatal(1, "cyclic token duplicate was not suppressed");
        transact(0);

        // A new epoch clears the filter and permits the same token again.
        event_epoch = 16'd5;
        #1;
        if (token_duplicate || !token_accepted) $fatal(1, "new epoch did not clear token history");
        transact(1);
        event_valid = 0;

        // A shared PE switches virtual-node context without carrying Bloom bits across nodes.
        event_valid = 1;
        event_epoch = 16'd8;
        event_token = 32'h89ABCDEF;
        node_id = 10'd17;
        #1;
        if (!token_accepted || token_duplicate)
            $fatal(1, "first virtual-node context was not accepted");
        transact(1);
        if (node_id_out !== 10'd17)
            $fatal(1, "forwarded node context did not match the selected virtual node");
        node_id = 10'd18;
        #1;
        if (!token_accepted || token_duplicate)
            $fatal(1, "Bloom history leaked between virtual-node contexts");
        transact(1);
        if (node_id_out !== 10'd18)
            $fatal(1, "second virtual-node context was not forwarded");
        event_valid = 0;

        // Distribute 1.0 Q16.16 over three neighbors, conserving all low bits.
        credit_in_q16_16 = 32'h00010000;
        neighbor_count = 3;
        split_valid = 1;
        credit_sum = 0;
        for (i = 0; i < 3; i = i + 1) begin
            neighbor_index = i;
            transact(1);
            if (credit_out_q16_16 !== ((i == 0) ? 32'h00005556 : 32'h00005555))
                $fatal(1, "credit split mismatch for neighbor %0d: %h",
                       i, credit_out_q16_16);
            credit_sum = credit_sum + credit_out_q16_16;
        end
        split_valid = 0;
        if (credit_sum !== 32'h00010000)
            $fatal(1, "fixed-point credit was not conserved: %h", credit_sum);

        // Full-width credit uses exact quotient/remainder with low-index extras.
        credit_in_q16_16 = 32'hFFFFFFFF;
        neighbor_count = 7;
        split_valid = 1;
        neighbor_index = 0;
        transact(1);
        if (credit_out_q16_16 !== 32'h24924925)
            $fatal(1, "full-width credit quotient/remainder was incorrect");
        neighbor_index = 6;
        transact(1);
        if (credit_out_q16_16 !== 32'h24924924)
            $fatal(1, "full-width credit quotient was incorrect");
        split_valid = 0;

        $display("PASS: qra_node_unit GALS handshake, quiescence, threshold, epoch filter, and credit conservation");
        $finish;
    end
endmodule
