# The example assumes test_clock is inactive while the LBIST clock runs.
add_input_constraints test_clock -c0
# Set project reset and PLL controls from the actual clock/reset architecture.
# An OCC NCP may require mcp_bounding_en or additional static DFT signals.
