export DESIGN_NAME = qra_node_unit
export PLATFORM = sky130hd
ACC_OPENROAD_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
export VERILOG_FILES = $(ACC_OPENROAD_DIR)/../qra_node_unit.sv
export SDC_FILE = $(ACC_OPENROAD_DIR)/constraint.sdc
export CLOCK_PERIOD = 10.0
export CORE_UTILIZATION = 30
export PLACE_DENSITY = 0.35
