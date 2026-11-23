# Match the frequencies in the patterns specification to the real clock sources.
add_clocks core_clk -period 10ns -free_running
add_clocks lbist_shift_clk -period 20ns -free_running
add_input_constraints scan_en -c0
