# Template. Supply $top, $tsdb_dir, $mapped_netlist, $tessent_libraries.
set_context dft -scan -design_id gate
set_tsdb_output_directory $tsdb_dir
open_tsdb $tsdb_dir
foreach lib $tessent_libraries {read_cell_library $lib}
read_verilog $mapped_netlist
read_design $top -design_id rtl2 -no_hdl
set_current_design $top
check_design_rules
# Use the exact integrated instance found using ICL and hierarchy reports.
# Set $edt_instance to a single verified instance, not the module name.
if {![info exists edt_instance] || [llength $edt_instance] != 1} {
    error "Set edt_instance to a verified EDT instance"
}
add_scan_mode edt_mode -edt_instances $edt_instance
analyze_scan_chains
report_scan_chains
insert_test_logic
report_scan_chains
