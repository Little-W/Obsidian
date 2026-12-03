# Run after process_patterns_specification, in the corresponding Tessent session.
# Provide sim_models as a list of all macro, pad and standard-cell Verilog files.
if {![info exists sim_models] || [llength $sim_models] == 0} {error "Set sim_models"}
set library_args {}
foreach path $sim_models {
    if {![file isfile $path]} {error "Missing simulation model: $path"}
    lappend library_args -v $path
}
set_simulation_library_sources {*}$library_args
run_testbench_simulations
check_testbench_simulations -report_status
