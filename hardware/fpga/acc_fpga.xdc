# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

# Generic 100 MHz timing budget for Artix-7 / Zynq-7000 designs.
# Add board-specific PACKAGE_PIN / IOSTANDARD constraints in the project file.
create_clock -name sys_clk -period 10.000 [get_ports clk]
set_clock_uncertainty 0.200 [get_clocks sys_clk]

set data_inputs [remove_from_collection [all_inputs] [get_ports {clk rst_n}]]
set_input_delay -clock sys_clk -max 2.000 $data_inputs
set_input_delay -clock sys_clk -min 0.000 $data_inputs
set_output_delay -clock sys_clk -max 2.000 [all_outputs]
set_output_delay -clock sys_clk -min 0.000 [all_outputs]

set_false_path -from [get_ports rst_n]
