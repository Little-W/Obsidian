# Use as setup1 in a physical-block RTL pass with supported MemoryBIST macros.
# Register paths for Memory TCD and macro Verilog before design elaboration.
set_design_level physical_block
set_dft_specification_requirements -memory_test on
add_clocks 0 $memory_clock
report_memory_instances
