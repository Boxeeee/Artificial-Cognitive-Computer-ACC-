// Copyright (c) 2026 BOX
// ORCID: https://orcid.org/0009-0004-8118-3626
// SPDX-License-Identifier: Apache-2.0

module qra_node_unit #(
    parameter logic [15:0] THETA_BASE = 16'h0080,
    parameter logic [15:0] U_CRIT = 16'h00C0,
    parameter logic [15:0] ALPHA = 16'h0040,
    parameter integer NODE_ID_WIDTH = 10
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        req_in,
    output logic        ack_out,
    output logic        req_out,
    input  logic        ack_in,
    input  logic [NODE_ID_WIDTH-1:0] node_id,
    output logic [NODE_ID_WIDTH-1:0] node_id_out,
    input  logic [15:0] urgency_q8_8,
    input  logic [15:0] rho_local_q8_8,
    input  logic [15:0] event_score_q8_8,
    output logic [15:0] threshold_q8_8,
    output logic        event_accepted,

    input  logic        event_valid,
    input  logic [31:0] event_token,
    input  logic [15:0] event_epoch,
    output logic        token_duplicate,
    output logic        token_accepted,

    input  logic        split_valid,
    input  logic [31:0] credit_in_q16_16,
    input  logic [7:0]  neighbor_count,
    input  logic [7:0]  neighbor_index,
    output logic        credit_valid,
    output logic [31:0] credit_out_q16_16,
    output logic        is_quiescent
);
    typedef enum logic [2:0] {
        QUIESCENT,
        EVALUATE_EVENT,
        WAIT_CREDIT_DIVIDE,
        WAIT_ACK_HIGH,
        WAIT_ACK_LOW,
        WAIT_REQ_LOW
    } handshake_state_t;

    handshake_state_t handshake_state;
    logic req_in_sync;
    logic req_in_meta;
    logic ack_in_sync;
    logic ack_in_meta;
    logic gated_clk_en;
    logic [63:0] epoch_bloom;
    logic [15:0] active_epoch;
    logic [NODE_ID_WIDTH-1:0] active_node_id;
    logic [5:0] node_id_fold;
    logic [5:0] hash_one;
    logic [5:0] hash_two;
    logic bloom_epoch_matches;
    logic [63:0] bloom_hash_one_mask;
    logic [63:0] bloom_hash_two_mask;
    logic [31:0] alpha_product;
    logic [31:0] dividend_shift;
    logic [31:0] divider_quotient;
    logic [31:0] credit_quotient;
    logic [7:0] divider_remainder;
    logic [7:0] credit_remainder;
    logic [7:0] divider_divisor;
    logic [7:0] divider_neighbor_index;
    logic [4:0] divider_iteration;
    logic [8:0] divider_trial_remainder;
    logic [8:0] divider_subtracted_remainder;
    logic divider_quotient_bit;
    integer fold_index;

    assign is_quiescent = handshake_state == QUIESCENT;
    assign gated_clk_en = req_in || !is_quiescent;

    always_comb begin
        alpha_product = {16'b0, ALPHA} * {16'b0, rho_local_q8_8};
        threshold_q8_8 = THETA_BASE;
        if (urgency_q8_8 < U_CRIT)
            threshold_q8_8 = THETA_BASE + (alpha_product >> 8);
        event_accepted = event_score_q8_8 >= threshold_q8_8;

        node_id_fold = '0;
        for (fold_index = 0; fold_index < NODE_ID_WIDTH; fold_index = fold_index + 1)
            node_id_fold[fold_index % 6] = node_id_fold[fold_index % 6] ^ node_id[fold_index];
        hash_one = event_token[5:0] ^ node_id_fold;
        hash_two = event_token[11:6] ^ event_token[17:12] ^
                   event_token[23:18] ^ event_token[29:24] ^
                   {event_token[31:30], event_token[5:2]} ^
                   {node_id_fold[2:0], node_id_fold[5:3]} ^ event_epoch[5:0];
        bloom_hash_one_mask = 64'b1 << hash_one;
        bloom_hash_two_mask = 64'b1 << hash_two;
        bloom_epoch_matches = event_epoch == active_epoch &&
                              node_id == active_node_id;
        token_duplicate = event_valid && bloom_epoch_matches &&
                          epoch_bloom[hash_one] && epoch_bloom[hash_two];
        token_accepted = event_valid && !token_duplicate;

        divider_trial_remainder = {divider_remainder, dividend_shift[31]};
        divider_quotient_bit = divider_trial_remainder >= {1'b0, divider_divisor};
        divider_subtracted_remainder = divider_trial_remainder -
                                       {1'b0, divider_divisor};
        credit_quotient = divider_quotient;
        credit_remainder = divider_remainder;
        credit_out_q16_16 = credit_quotient +
                            (divider_neighbor_index < credit_remainder);
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            handshake_state <= QUIESCENT;
            req_in_meta <= 1'b0;
            req_in_sync <= 1'b0;
            ack_in_meta <= 1'b0;
            ack_in_sync <= 1'b0;
            ack_out <= 1'b0;
            req_out <= 1'b0;
            epoch_bloom <= '0;
            active_epoch <= '0;
            active_node_id <= '0;
            node_id_out <= '0;
            dividend_shift <= '0;
            divider_quotient <= '0;
            divider_remainder <= '0;
            divider_divisor <= '0;
            divider_neighbor_index <= '0;
            divider_iteration <= '0;
            credit_valid <= 1'b0;
        end else if (gated_clk_en) begin
            req_in_meta <= req_in;
            req_in_sync <= req_in_meta;
            ack_in_meta <= ack_in;
            ack_in_sync <= ack_in_meta;

            case (handshake_state)
                QUIESCENT: begin
                    ack_out <= 1'b0;
                    req_out <= 1'b0;
                    if (req_in_sync)
                        handshake_state <= EVALUATE_EVENT;
                end
                EVALUATE_EVENT: begin
                    node_id_out <= node_id;

                    if (event_valid) begin
                        if (!bloom_epoch_matches) begin
                            epoch_bloom <= bloom_hash_one_mask | bloom_hash_two_mask;
                            active_epoch <= event_epoch;
                            active_node_id <= node_id;
                        end else if (!token_duplicate) begin
                            epoch_bloom <= epoch_bloom |
                                           bloom_hash_one_mask |
                                           bloom_hash_two_mask;
                        end
                    end

                    if (split_valid && neighbor_count != 0 &&
                        neighbor_index < neighbor_count) begin
                        dividend_shift <= credit_in_q16_16;
                        divider_quotient <= '0;
                        divider_remainder <= '0;
                        divider_divisor <= neighbor_count;
                        divider_neighbor_index <= neighbor_index;
                        divider_iteration <= '0;
                        handshake_state <= WAIT_CREDIT_DIVIDE;
                    end else if (event_valid && event_accepted && token_accepted) begin
                        req_out <= 1'b1;
                        handshake_state <= WAIT_ACK_HIGH;
                    end else begin
                        ack_out <= 1'b1;
                        handshake_state <= WAIT_REQ_LOW;
                    end
                end
                WAIT_CREDIT_DIVIDE: begin
                    dividend_shift <= {dividend_shift[30:0], 1'b0};
                    divider_quotient <= {
                        divider_quotient[30:0], divider_quotient_bit
                    };
                    divider_remainder <= divider_quotient_bit ?
                                         divider_subtracted_remainder[7:0] :
                                         divider_trial_remainder[7:0];
                    if (divider_iteration == 5'd31) begin
                        credit_valid <= 1'b1;
                        req_out <= 1'b1;
                        handshake_state <= WAIT_ACK_HIGH;
                    end else begin
                        divider_iteration <= divider_iteration + 1'b1;
                    end
                end
                WAIT_ACK_HIGH: begin
                    if (ack_in_sync) begin
                        req_out <= 1'b0;
                        credit_valid <= 1'b0;
                        handshake_state <= WAIT_ACK_LOW;
                    end
                end
                WAIT_ACK_LOW: begin
                    if (!ack_in_sync) begin
                        ack_out <= 1'b1;
                        handshake_state <= WAIT_REQ_LOW;
                    end
                end
                WAIT_REQ_LOW: begin
                    if (!req_in_sync) begin
                        ack_out <= 1'b0;
                        handshake_state <= QUIESCENT;
                    end
                end
                default: handshake_state <= QUIESCENT;
            endcase
        end
    end
endmodule
