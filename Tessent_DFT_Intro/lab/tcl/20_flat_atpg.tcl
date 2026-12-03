source [file join [file dirname [info script]] project_common.tcl]
set cfg [lab::config]
lab::require_commands {set_context set_tsdb_output_directory read_cell_library open_tsdb read_design
    set_current_design set_current_mode import_scan_mode add_input_constraints set_system_mode
    report_drc_rules set_fault_type add_faults create_patterns report_statistics write_tsdb_data
    write_patterns}
lab::require_files [dict get $cfg libraries]
set run [dict get $cfg run_root]
set tsdb [file join $run tsdb]
set stamp [file join $run scan complete.txt]
lab::require_files [list $stamp]
set fh [open $stamp r]
try {set receipt [string trim [read $fh]]} finally {close $fh}
set expected [list [dict get $cfg top] [dict get $cfg scan_design_id] [dict get $cfg scan_mode]]
if {$receipt ne $expected || ![file isdirectory $tsdb]} {error "Scan receipt and TSDB must match this project"}
set out [file join $run stuck_at]
if {[file exists $out]} {error "ATPG output already exists: $out"}
file mkdir $out
set_context patterns -scan
set_tsdb_output_directory $tsdb
open_tsdb $tsdb
lab::load_libraries $cfg
read_design [dict get $cfg top] -design_id [dict get $cfg scan_design_id]
set_current_design [dict get $cfg top]
set_current_mode flat_stuck_at
import_scan_mode [dict get $cfg scan_mode]
# Keep the inactive reset condition explicit for slow shift and capture.
add_input_constraints -c1 [dict get $cfg reset_n]
if {[catch {set_system_mode analysis} detail opts]} {
    if {[catch {report_drc_rules -fails_summary} report_error]} {
        puts stderr "DRC summary unavailable: $report_error"
    }
    return -options $opts $detail
}
report_drc_rules -fails_summary > [file join $out drc.rpt]
set_fault_type stuck
add_faults -all
create_patterns
report_statistics -detailed_analysis > [file join $out statistics.rpt]
write_tsdb_data -replace
write_patterns [file join $out stuck_serial.v] -verilog -serial -replace
write_patterns [file join $out stuck_parallel.v] -verilog -parallel -pattern_sets scan -replace
write_patterns [file join $out stuck.stil] -stil -replace
