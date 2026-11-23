# Strict command double for Tcl driver tests. It does not implement Tessent.
namespace eval ::mock {variable mode setup; variable context {}; variable history {}; variable checks {}}
proc ::mock::require_seen {name} {
    variable history
    if {$name ni $history} {error "Mock ordering requirement not met: $name"}
}
proc ::mock::dispatch {command args} {
    variable mode; variable context; variable history
    puts [list MOCK_CALL $command {*}$args]
    switch -- $command {
        set_context {set context $args; set mode setup; set history {}}
        set_system_mode {set mode [lindex $args 0]}
        get_instances {
            set pattern [lindex $args end]
            if {[info exists ::env(MOCK_MISSING_OBJECT)]} {return {}}
            if {[string match *edt_lbist* $pattern]} {return {soc/u_edt}}
            if {[string match *tessent_lbist* $pattern]} {return {soc/u_lbist}}
            if {[string match *tessent_occ* $pattern]} {return {soc/u_occ}}
            return {}
        }
        get_ports {return [list [lindex $args 0]]}
        get_name_list {return [lindex $args 0]}
        create_dft_specification {
            require_seen check_design_rules
            lappend history $command
            return /DftSpecification(soc,rtl_lbist)
        }
        process_dft_specification {
            require_seen create_dft_specification; require_seen read_config_data
            if {[lindex $context 0] ne "dft" || "-rtl" ni $context} {error "Mock IP context mismatch"}
        }
        extract_icl {require_seen process_dft_specification}
        analyze_test_points {
            if {$mode ne "analysis" || "-test_points" ni $context || "-scan" ni $context} {error "Mock scan context mismatch"}
        }
        analyze_xbounding {require_seen analyze_test_points}
        analyze_scan_chains {require_seen analyze_xbounding; require_seen add_scan_mode}
        insert_test_logic {require_seen analyze_scan_chains}
        simulate_patterns {
            if {[lindex $context 0] ne "patterns" || "-scan" ni $context || $mode ne "analysis"} {error "Mock simulation context mismatch"}
            if {$args ne {-source bist -store_patterns all}} {error "Mock LBIST pattern source mismatch"}
            foreach prerequisite {import_scan_mode add_core_instances set_lbist_controller_options set_external_capture_options add_faults set_random_patterns} {require_seen $prerequisite}
        }
        write_tsdb_data {require_seen simulate_patterns}
        create_patterns_specification {
            if {[lindex $context 0] ne "patterns" || "-ijtag" ni $context || $mode ne "analysis"} {error "Mock IJTAG context mismatch"}
            lappend history $command
            return /PatternsSpecification(soc,gate_lbist,signoff)
        }
        process_patterns_specification {require_seen create_patterns_specification; require_seen read_config_data}
        run_testbench_simulations {require_seen process_patterns_specification; require_seen set_simulation_library_sources}
        check_testbench_simulations {require_seen run_testbench_simulations}
        dofile {uplevel #0 [list source [lindex $args 0]]}
        write_design_import_script - write_test_point_dofile - write_patterns {
            # File writing remains disabled in this command double.
        }
        default {}
    }
    lappend history $command
    return {}
}
foreach command {
    set_context set_tsdb_output_directory open_tsdb read_cell_library read_design
    read_verilog set_current_design set_design_level get_ports get_instances get_name_list
    add_dft_signals add_clocks add_input_constraints add_notest_points
    set_dft_specification_requirements report_clocks report_dft_signals check_design_rules
    create_dft_specification report_config_syntax report_config_data read_config_data
    process_dft_specification extract_icl write_design_import_script read_sdc
    set_test_point_types set_test_point_analysis_options set_system_mode analyze_test_points
    analyze_xbounding add_scan_mode analyze_scan_chains write_test_point_dofile insert_test_logic
    set_current_mode read_core_descriptions import_scan_mode add_core_instances dofile
    set_lbist_controller_options set_static_dft_signal_values report_static_dft_signal_settings
    read_procfile set_external_capture_options set_fault_type add_faults set_random_patterns
    simulate_patterns report_statistics write_patterns write_tsdb_data
    create_patterns_specification process_patterns_specification set_simulation_library_sources
    run_testbench_simulations check_testbench_simulations help
} {
    interp alias {} ::$command {} ::mock::dispatch $command
}
if {[info exists ::env(MOCK_OMIT_COMMAND)]} {rename ::$::env(MOCK_OMIT_COMMAND) {}}
source $::env(MOCK_DRIVER)
