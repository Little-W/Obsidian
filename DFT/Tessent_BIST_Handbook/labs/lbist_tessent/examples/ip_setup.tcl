# Template for a block whose listed clock and control ports already exist.
# Use with hybrid_single_clock.dftspec after reviewing the generated DFT signals.
add_dft_signals ltest_en int_ltest_en ext_ltest_en
add_dft_signals control_test_point_en observe_test_point_en x_bounding_en
add_dft_signals scan_en edt_update -source_node {scan_en edt_update}
add_dft_signals test_clock -source_node test_clock
add_dft_signals edt_clock shift_capture_clock -create_from_other_signals
add_clocks core_clk -period 10ns
add_clocks lbist_shift_clk -period 20ns
# If OST is enabled in site_setup.tcl, create its control signal during IP insertion.
if {$::lbist_lab::cfg(enable_ost)} {
    add_dft_signals capture_per_cycle_static_en
}
# Add pre-existing MemoryBIST mini-OCC core instances here when the design has them.
