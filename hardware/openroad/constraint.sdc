create_clock -name core_clock -period 10.0 [get_ports clk]

set_input_delay 1.0 -clock core_clock [get_ports {rst_n node_id* urgency_q8_8* rho_local_q8_8* event_score_q8_8* event_valid event_token* event_epoch* split_valid credit_in_q16_16* neighbor_count* neighbor_index*}]
set_output_delay 1.0 -clock core_clock [get_ports {ack_out req_out node_id_out* threshold_q8_8* event_accepted token_duplicate token_accepted credit_valid credit_out_q16_16* is_quiescent}]

# req/ack are asynchronous GALS boundary signals. Exclude only the paths into
# the first synchronizer stages; all downstream logic remains timed normally.
set_false_path -from [get_ports req_in] -to [get_pins -hierarchical *req_in_meta*/D]
set_false_path -from [get_ports ack_in] -to [get_pins -hierarchical *ack_in_meta*/D]
