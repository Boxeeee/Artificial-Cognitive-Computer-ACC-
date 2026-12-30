`timescale 1ns/1ps

module tb_qra_node_unit;
    logic clk = 0;
    logic rst_n = 0;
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
    logic [31:0] credit_sum;
    integer i;

    always #5 clk = ~clk;

    qra_node_unit dut (.*);

    initial begin
        repeat (2) @(posedge clk);
        rst_n = 1;
        @(negedge clk);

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
        @(posedge clk);
        @(negedge clk);
        #1;
        if (!token_duplicate || token_accepted) $fatal(1, "cyclic token duplicate was not suppressed");

        // A new epoch clears the filter and permits the same token again.
        event_epoch = 16'd5;
        #1;
        if (token_duplicate || !token_accepted) $fatal(1, "new epoch did not clear token history");
        @(posedge clk);
        @(negedge clk);
        event_valid = 0;

        // Distribute 1.0 Q16.16 over three neighbors, conserving all low bits.
        credit_in_q16_16 = 32'h00010000;
        neighbor_count = 3;
        split_valid = 1;
        credit_sum = 0;
        for (i = 0; i < 3; i = i + 1) begin
            neighbor_index = i;
            #1;
            @(posedge clk);
            #1;
            if (!credit_valid) $fatal(1, "credit split output was not valid");
            credit_sum = credit_sum + credit_out_q16_16;
            @(negedge clk);
        end
        split_valid = 0;
        if (credit_sum !== 32'h00010000)
            $fatal(1, "fixed-point credit was not conserved: %h", credit_sum);

        $display("PASS: qra_node_unit threshold, epoch filter, and credit conservation");
        $finish;
    end
endmodule
