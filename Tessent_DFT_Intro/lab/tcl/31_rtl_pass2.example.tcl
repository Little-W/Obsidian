# Template. Populate $setup2 and $edits2 using the design and installation.
set_context dft -rtl -design_id rtl2
set_tsdb_output_directory $tsdb_dir
open_tsdb $tsdb_dir
foreach lib $tessent_libraries {read_cell_library $lib}
read_design $top -design_id rtl1
set_current_design $top
source $setup2
check_design_rules
set spec [create_dft_specification -sri_sib_list {occ edt}]
source $edits2
report_config_data $spec
process_dft_specification -validate_only
process_dft_specification
extract_icl
# Optional synthesis import script. Choose the path required by your synthesis session.
if {[info exists synthesis_load_script] && $synthesis_load_script ne ""} {
    write_design_import_script $synthesis_load_script -replace
}
