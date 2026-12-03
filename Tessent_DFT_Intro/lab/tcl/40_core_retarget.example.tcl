# Read one core's stuck-at patterns at the chip level, per Shell 2021.3 Example 5-11.
# Set all project variables below before sourcing this template in a fresh session.
set_context patterns -scan_retargeting
set_tsdb_output_directory $chip_tsdb
open_tsdb $chip_tsdb
foreach path $child_tsdbs {open_tsdb $path}
foreach path $tessent_libraries {read_cell_library $path}
# Optional setup of pad, analog macro or other model sources before read_design.
if {[info exists model_setup] && $model_setup ne ""} {source $model_setup}
read_design $top -design_id $chip_scan_id
foreach {module design_id} $graybox_views {
    read_design $module -design_id $design_id -view graybox
}
set_current_design $top
set_current_mode $chip_retarget_mode
# The source file sets the actual chip-level retargeting DFT signal values.
source $retarget_mode_setup
add_core_instances -instances [list $core_instance] -core $core_module -mode $core_atpg_mode
report_core_descriptions
report_clocks
set_system_mode analysis
write_tsdb_data -replace
read_patterns -module $core_module -fault_type stuck -mode $core_atpg_mode
# If the project needs extra initialization, use its verified capture setup.
if {[info exists capture_setup] && $capture_setup ne ""} {source $capture_setup}
write_patterns "${output_prefix}_serial.v" -verilog -serial -replace
write_patterns "${output_prefix}.stil" -stil -replace
