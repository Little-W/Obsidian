# Optional Design Compiler adapter for the four-bit teaching RTL.
# DFT_TARGET_DB and DFT_MAPPED_NETLIST are absolute paths.
foreach key {DFT_TARGET_DB DFT_MAPPED_NETLIST} {
    if {![info exists ::env($key)] || $::env($key) eq ""} {error "Set $key first"}
}
set target [file normalize $::env(DFT_TARGET_DB)]
if {![file isfile $target]} {error "Missing target library: $target"}
set out [file normalize $::env(DFT_MAPPED_NETLIST)]
if {[file exists $out]} {error "Choose a new output path: $out"}
file mkdir [file dirname $out]
set rtl [file normalize [file join [file dirname [info script]] ../rtl/dft_demo_top.v]]
set_app_var target_library [list $target]
set_app_var link_library [list * $target]
read_verilog $rtl
current_design dft_demo_top
if {![link]} {error "Unresolved reference in dft_demo_top"}
# Example period in the time unit of this library. Use the project SDC for real designs.
create_clock -name clk -period 10 [get_ports clk]
check_design
compile_ultra
report_timing
report_area
write_file -format verilog -hierarchy -output $out
