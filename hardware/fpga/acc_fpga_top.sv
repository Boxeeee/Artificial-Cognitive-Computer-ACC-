// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0

module acc_fpga_top #(
    parameter integer NODE_COUNT = 4,
    parameter integer NODE_ID_WIDTH = (NODE_COUNT <= 1) ? 1 : $clog2(NODE_COUNT)
) (
    input  logic clk,
    input  logic rst_n,
    input  logic [NODE_COUNT-1:0] req_in,
    output logic [NODE_COUNT-1:0] ack_out,
    output logic [NODE_COUNT-1:0] req_out,
    input  logic [NODE_COUNT-1:0] ack_in,
    input  logic [NODE_COUNT*NODE_ID_WIDTH-1:0] node_id,
    output logic [NODE_COUNT*NODE_ID_WIDTH-1:0] node_id_out,
    input  logic [NODE_COUNT*16-1:0] urgency_q8_8,
    input  logic [NODE_COUNT*16-1:0] rho_local_q8_8,
    input  logic [NODE_COUNT*16-1:0] event_score_q8_8,
    output logic [NODE_COUNT*16-1:0] threshold_q8_8,
    output logic [NODE_COUNT-1:0] event_accepted,
    input  logic [NODE_COUNT-1:0] event_valid,
    input  logic [NODE_COUNT*32-1:0] event_token,
    input  logic [NODE_COUNT*16-1:0] event_epoch,
    output logic [NODE_COUNT-1:0] token_duplicate,
    output logic [NODE_COUNT-1:0] token_accepted,
    input  logic [NODE_COUNT-1:0] split_valid,
    input  logic [NODE_COUNT*32-1:0] credit_in_q16_16,
    input  logic [NODE_COUNT*8-1:0] neighbor_count,
    input  logic [NODE_COUNT*8-1:0] neighbor_index,
    output logic [NODE_COUNT-1:0] credit_valid,
    output logic [NODE_COUNT*32-1:0] credit_out_q16_16,
    output logic [NODE_COUNT-1:0] is_quiescent
);
    logic rst_meta;
    logic rst_sync_n;

    logic [NODE_COUNT-1:0] req_in_reg;
    logic [NODE_COUNT-1:0] ack_in_reg;
    logic [NODE_COUNT*NODE_ID_WIDTH-1:0] node_id_reg;
    logic [NODE_COUNT*16-1:0] urgency_reg;
    logic [NODE_COUNT*16-1:0] rho_reg;
    logic [NODE_COUNT*16-1:0] score_reg;
    logic [NODE_COUNT-1:0] event_valid_reg;
    logic [NODE_COUNT*32-1:0] event_token_reg;
    logic [NODE_COUNT*16-1:0] event_epoch_reg;
    logic [NODE_COUNT-1:0] split_valid_reg;
    logic [NODE_COUNT*32-1:0] credit_in_reg;
    logic [NODE_COUNT*8-1:0] neighbor_count_reg;
    logic [NODE_COUNT*8-1:0] neighbor_index_reg;

    logic [NODE_COUNT-1:0] core_ack_out;
    logic [NODE_COUNT-1:0] core_req_out;
    logic [NODE_COUNT*NODE_ID_WIDTH-1:0] core_node_id_out;
    logic [NODE_COUNT*16-1:0] core_threshold;
    logic [NODE_COUNT-1:0] core_event_accepted;
    logic [NODE_COUNT-1:0] core_token_duplicate;
    logic [NODE_COUNT-1:0] core_token_accepted;
    logic [NODE_COUNT-1:0] core_credit_valid;
    logic [NODE_COUNT*32-1:0] core_credit_out;
    logic [NODE_COUNT-1:0] core_is_quiescent;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rst_meta <= 1'b0;
            rst_sync_n <= 1'b0;
        end else begin
            rst_meta <= 1'b1;
            rst_sync_n <= rst_meta;
        end
    end

    always_ff @(posedge clk or negedge rst_sync_n) begin
        if (!rst_sync_n) begin
            req_in_reg <= '0;
            ack_in_reg <= '0;
            node_id_reg <= '0;
            urgency_reg <= '0;
            rho_reg <= '0;
            score_reg <= '0;
            event_valid_reg <= '0;
            event_token_reg <= '0;
            event_epoch_reg <= '0;
            split_valid_reg <= '0;
            credit_in_reg <= '0;
            neighbor_count_reg <= '0;
            neighbor_index_reg <= '0;
            ack_out <= '0;
            req_out <= '0;
            node_id_out <= '0;
            threshold_q8_8 <= '0;
            event_accepted <= '0;
            token_duplicate <= '0;
            token_accepted <= '0;
            credit_valid <= '0;
            credit_out_q16_16 <= '0;
            is_quiescent <= '1;
        end else begin
            req_in_reg <= req_in;
            ack_in_reg <= ack_in;
            node_id_reg <= node_id;
            urgency_reg <= urgency_q8_8;
            rho_reg <= rho_local_q8_8;
            score_reg <= event_score_q8_8;
            event_valid_reg <= event_valid;
            event_token_reg <= event_token;
            event_epoch_reg <= event_epoch;
            split_valid_reg <= split_valid;
            credit_in_reg <= credit_in_q16_16;
            neighbor_count_reg <= neighbor_count;
            neighbor_index_reg <= neighbor_index;
            ack_out <= core_ack_out;
            req_out <= core_req_out;
            node_id_out <= core_node_id_out;
            threshold_q8_8 <= core_threshold;
            event_accepted <= core_event_accepted;
            token_duplicate <= core_token_duplicate;
            token_accepted <= core_token_accepted;
            credit_valid <= core_credit_valid;
            credit_out_q16_16 <= core_credit_out;
            is_quiescent <= core_is_quiescent;
        end
    end

    genvar node;
    generate
        for (node = 0; node < NODE_COUNT; node = node + 1) begin : g_qra_nodes
            qra_node_unit #(
                .NODE_ID_WIDTH(NODE_ID_WIDTH)
            ) qra_node (
                .clk(clk),
                .rst_n(rst_sync_n),
                .req_in(req_in_reg[node]),
                .ack_out(core_ack_out[node]),
                .req_out(core_req_out[node]),
                .ack_in(ack_in_reg[node]),
                .node_id(node_id_reg[node*NODE_ID_WIDTH +: NODE_ID_WIDTH]),
                .node_id_out(core_node_id_out[node*NODE_ID_WIDTH +: NODE_ID_WIDTH]),
                .urgency_q8_8(urgency_reg[node*16 +: 16]),
                .rho_local_q8_8(rho_reg[node*16 +: 16]),
                .event_score_q8_8(score_reg[node*16 +: 16]),
                .threshold_q8_8(core_threshold[node*16 +: 16]),
                .event_accepted(core_event_accepted[node]),
                .event_valid(event_valid_reg[node]),
                .event_token(event_token_reg[node*32 +: 32]),
                .event_epoch(event_epoch_reg[node*16 +: 16]),
                .token_duplicate(core_token_duplicate[node]),
                .token_accepted(core_token_accepted[node]),
                .split_valid(split_valid_reg[node]),
                .credit_in_q16_16(credit_in_reg[node*32 +: 32]),
                .neighbor_count(neighbor_count_reg[node*8 +: 8]),
                .neighbor_index(neighbor_index_reg[node*8 +: 8]),
                .credit_valid(core_credit_valid[node]),
                .credit_out_q16_16(core_credit_out[node*32 +: 32]),
                .is_quiescent(core_is_quiescent[node])
            );
        end
    endgenerate
endmodule
