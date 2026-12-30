// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0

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
        dynamic_threshold = 8'd166;

        @(negedge clk);
        @(negedge clk);
        rst_n = 1;

        @(negedge clk);
        event_valid = 1; relevance = 8'd25; urgency = 8'd51; confidence = 8'd204;
        @(posedge clk); #1;
        if (wake_core !== 1'b0) $fatal(1, "Noise woke core!");
        else $display("PASS: Sub-threshold noise filtered (wake_core=0)");

        @(negedge clk);
        relevance = 8'd230; urgency = 8'd230; confidence = 8'd242;
        @(posedge clk); #1;
        if (wake_core !== 1'b1) $fatal(1, "Critical alert missed!");
        else $display("PASS: Critical alert woke core (wake_core=1)");

        @(negedge clk);
        event_valid = 0;
        @(posedge clk); #1;
        if (wake_core !== 1'b0) $fatal(1, "Did not return to quiescence!");
        else $display("PASS: Returned to quiescent state (wake_core=0)");

        $finish;
    end
endmodule
