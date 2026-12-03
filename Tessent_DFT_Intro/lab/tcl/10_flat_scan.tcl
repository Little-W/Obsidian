source [file join [file dirname [info script]] project_common.tcl]
set cfg [lab::config]
lab::require_commands {set_context set_tsdb_output_directory read_cell_library read_verilog
    set_current_design add_clocks add_input_constraints set_scan_signals set_system_mode
    report_drc_rules add_scan_mode analyze_scan_chains report_scan_chains insert_test_logic
    report_scan_cells write_design}
lab::require_files [concat [dict get $cfg libraries] [list [dict get $cfg scan_input]]]
set run [dict get $cfg run_root]
set scan_dir [file join $run scan]
if {[file exists $run]} {error "Choose a new run_root for scan insertion: $run"}
file mkdir $scan_dir
set_context dft -scan -design_id [dict get $cfg scan_design_id]
set_tsdb_output_directory [file join $run tsdb]
lab::load_libraries $cfg
read_verilog [dict get $cfg scan_input]
set_current_design [dict get $cfg top]
add_clocks 0 [dict get $cfg clock]
add_input_constraints -c1 [dict get $cfg reset_n]
set_scan_signals -sen [dict get $cfg scan_enable]
# Capture diagnostics before changing the design.
if {[catch {set_system_mode analysis} detail opts]} {
    if {[catch {report_drc_rules -fails_summary} report_error]} {
        puts stderr "DRC summary unavailable: $report_error"
    }
    return -options $opts $detail
}
report_drc_rules -fails_summary > [file join $scan_dir drc.rpt]
add_scan_mode [dict get $cfg scan_mode] -type unwrapped -chain_count [dict get $cfg chains]
analyze_scan_chains
report_scan_chains > [file join $scan_dir chains_pre.rpt]
insert_test_logic -write_in_tsdb on
report_scan_chains > [file join $scan_dir chains_post.rpt]
report_scan_cells > [file join $scan_dir scan_cells.rpt]
write_design [file join $scan_dir [dict get $cfg top]_scan.v] -verilog -replace
lab::write_text [file join $scan_dir complete.txt] [list [dict get $cfg top] [dict get $cfg scan_design_id] [dict get $cfg scan_mode]]
