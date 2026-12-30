// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0
//
// Artificial Cognitive Computer (ACC) - QRA Edge Threshold Gate (RTL Reference)
// Exact integer arithmetic matching Python QRA scoring:
// Score = 0.5*relevance + 0.3*urgency + 0.2*confidence
// Equivalent scaled integer check: (5*relevance + 3*urgency + 2*confidence) >= (10*threshold)
// Note: Synchronous clock reference model for FPGA verification prior to async handshake design.
// Author: BOX

module qra_threshold_gate (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       event_valid,
    input  wire [7:0] relevance,         // Scaled 0..255 (representing 0.0..1.0)
    input  wire [7:0] urgency,           // Scaled 0..255
    input  wire [7:0] confidence,        // Scaled 0..255
    input  wire [7:0] dynamic_threshold, // Scaled 0..255 (e.g., 166 ~= 0.65)
    output reg        wake_core
);
    wire [11:0] weighted_sum;
    wire [11:0] scaled_threshold;

    assign weighted_sum     = (relevance * 12'd5) + (urgency * 12'd3) + (confidence * 12'd2);
    assign scaled_threshold = dynamic_threshold * 12'd10;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wake_core <= 1'b0;
        end else if (event_valid && (weighted_sum >= scaled_threshold)) begin
            wake_core <= 1'b1; // Wake local cognitive processing region
        end else begin
            wake_core <= 1'b0; // Remain in / return to quiescent state
        end
    end
endmodule
