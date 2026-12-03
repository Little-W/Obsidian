# Template. Supply variables and the project setup script in a fresh session.
# setup1 defines design level, pad/test signals, clocks and DFT requirements.
set_context dft -rtl -design_id rtl1
set_tsdb_output_directory $tsdb_dir
foreach lib $tessent_libraries {read_cell_library $lib}
if {[info exists source_setup1] && $source_setup1 ne ""} {source $source_setup1}
foreach src $rtl_files {read_verilog $src}
set_current_design $top
source $setup1
check_design_rules
set spec [create_dft_specification]
# Optionally source a configuration fragment that uses $spec.
if {[info exists edits1] && $edits1 ne ""} {source $edits1}
report_config_data $spec
process_dft_specification -validate_only
process_dft_specification
extract_icl
set patterns [create_patterns_specification]
report_config_data $patterns
process_patterns_specification
