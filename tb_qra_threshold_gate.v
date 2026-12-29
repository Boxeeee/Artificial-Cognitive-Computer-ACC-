// Testbench for qra_threshold_gate.v
// Verifies sub-threshold noise rejection and supra-threshold wake-up.
// Author: BOX

`timescale 1ns / 1ps

module tb_qra_threshold_gate;
    reg        clk;
    reg        rst_n;
    reg        event_valid;
    reg  [7:0] relevance;
    reg  [7:0] urgency;
    reg  [7:0] confidence;
    reg  [7:0] dynamic_threshold;
    wire       wake_core;

    qra_threshold_gate uut (
        .clk(clk),
        .rst_n(rst_n),
        .event_valid(event_valid),
        .relevance(relevance),
        .urgency(urgency),
        .confidence(confidence),
        .dynamic_threshold(dynamic_threshold),
        .wake_core(wake_core)
    );

    always #5 clk = ~clk;

    initial begin
        clk = 0;
        rst_n = 0;
        event_valid = 0;
        relevance = 0;
        urgency = 0;
        confidence = 0;
        dynamic_threshold = 8'd166; // ~0.65 * 255

        #15 rst_n = 1;

        // Test 1: Sub-threshold noise (rel=0.1, urg=0.2, conf=0.8 -> score=0.27 < 0.65)
        #10 event_valid = 1; relevance = 8'd25; urgency = 8'd51; confidence = 8'd204;
        #10 if (wake_core !== 1'b0) $display("FAIL: Noise woke core!");
            else $display("PASS: Sub-threshold noise filtered (wake_core=0)");

        // Test 2: Critical alert (rel=0.9, urg=0.9, conf=0.95 -> score=0.91 >= 0.65)
        #10 relevance = 8'd230; urgency = 8'd230; confidence = 8'd242;
        #10 if (wake_core !== 1'b1) $display("FAIL: Critical alert missed!");
            else $display("PASS: Critical alert woke core (wake_core=1)");

        // Test 3: Return to quiescence when event_valid drops
        #10 event_valid = 0;
        #10 if (wake_core !== 1'b0) $display("FAIL: Did not return to quiescence!");
            else $display("PASS: Returned to quiescent state (wake_core=0)");

        $finish;
    end
endmodule
