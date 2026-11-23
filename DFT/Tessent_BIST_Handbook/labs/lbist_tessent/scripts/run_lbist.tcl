# Tessent LBIST stage driver; command interfaces are indexed in command_sources.json.
# BIST_STAGE selects a stage. BIST_SITE selects a site_setup.tcl project copy.
namespace eval ::lbist_lab {
    variable script_dir [file dirname [file normalize [info script]]]
    variable site_dir
    variable cfg
    variable stage
    variable log_handle {}
}
proc ::lbist_lab::env_or {name fallback} {
    if {[info exists ::env($name)] && $::env($name) ne ""} {return $::env($name)}
    return $fallback
}
proc ::lbist_lab::emit {text} {
    variable log_handle
    puts $text
    if {$log_handle ne ""} {puts $log_handle $text; flush $log_handle}
}
proc ::lbist_lab::call {command args} {
    if {![llength [info commands ::$command]]} {
        error "Required Tessent command is unavailable: $command"
    }
    emit [list CALL $command {*}$args]
    return [uplevel #0 [list $command {*}$args]]
}
proc ::lbist_lab::resolve {path} {
    variable site_dir
    if {$path eq ""} {return ""}
    if {[file pathtype $path] eq "relative"} {set path [file join $site_dir $path]}
    return [file normalize $path]
}
proc ::lbist_lab::required {name} {
    variable cfg
    if {![info exists cfg($name)] || $cfg($name) eq ""} {
        error "Project setting is required: $name"
    }
    return $cfg($name)
}
proc ::lbist_lab::existing_file {name} {
    set path [resolve [required $name]]
    if {![file isfile $path] || ![file readable $path]} {error "Unreadable $name: $path"}
    return $path
}
proc ::lbist_lab::file_list {name {allow_empty 0}} {
    variable cfg
    if {!$allow_empty} {required $name}
    set out {}
    foreach path $cfg($name) {
        set path [resolve $path]
        if {![file isfile $path] || ![file readable $path]} {error "Unreadable $name input: $path"}
        lappend out $path
    }
    return $out
}
proc ::lbist_lab::hook {name {mandatory 0}} {
    variable cfg
    if {$cfg($name) eq ""} {
        if {$mandatory} {error "Project hook is required: $name"}
        return
    }
    set path [existing_file $name]
    emit [list PROJECT_HOOK $name $path]
    uplevel #0 [list source $path]
}
proc ::lbist_lab::positive_integer {name} {
    variable cfg
    if {![string is integer -strict $cfg($name)] || $cfg($name)<=0} {
        error "$name must be a positive integer"
    }
}
proc ::lbist_lab::check_ncp_weights {} {
    variable cfg
    set weights [required ncp_weights]
    if {[llength $weights]%2} {error "ncp_weights requires name/percentage pairs"}
    set seen {}; set total 0
    foreach {name percent} $weights {
        if {$name eq "" || $name in $seen} {error "NCP names must be nonempty and unique"}
        if {![string is integer -strict $percent] || $percent<0 || $percent>100} {
            error "NCP percentages must be integers from 0 to 100"
        }
        lappend seen $name; incr total $percent
    }
    if {$total!=100} {error "NCP percentages must sum to 100; actual sum is $total"}
}
proc ::lbist_lab::object_names {objects} {
    return [lsort [call get_name_list $objects]]
}
proc ::lbist_lab::select_instances {pattern expected description} {
    set objects [call get_instances -of_module $pattern]
    set names [object_names $objects]
    emit [list OBJECTS $description $names]
    if {[llength $names]!=$expected} {
        error "$description count: expected $expected, found [llength $names]; inspect the module pattern"
    }
    return $objects
}
proc ::lbist_lab::check_ports {} {
    variable cfg
    foreach port $cfg(required_ports) {
        set names [object_names [call get_ports $port]]
        if {[llength $names]!=1} {error "Expected one port for $port; found $names"}
    }
}
proc ::lbist_lab::load_libraries {} {
    call read_cell_library {*}[file_list libraries]
}
proc ::lbist_lab::open_database {} {
    variable cfg
    set db [resolve [required tsdb]]
    if {![file isdirectory $db]} {error "Input TSDB directory is missing: $db"}
    call set_tsdb_output_directory $db
    call open_tsdb $db
}
proc ::lbist_lab::inspect_environment {} {
    variable cfg; variable stage
    emit [list TCL_VERSION [info patchlevel]]
    emit [list EXECUTABLE [info nameofexecutable]]
    emit [list STAGE $stage]
    emit [list INSPECTED_RELEASE $cfg(inspected_release)]
    emit [list TESSENT_COMMAND_AVAILABLE [expr {[llength [info commands ::set_context]]>0}]]
    foreach name {top input_design_id ip_design_id scan_design_id fault_design_id fault_mode scan_mode} {
        emit [list SETTING $name $cfg($name)]
    }
    foreach name {tsdb output ip_config patterns_config} {emit [list PATH $name [resolve $cfg($name)]]}
    if {[llength [info commands ::set_context]]} {
        foreach command {set_context create_dft_specification report_config_syntax simulate_patterns set_lbist_controller_options write_test_point_dofile} {
            call help $command
        }
    }
    emit "Environment inspection completed. No design insertion or fault simulation was performed."
}
proc ::lbist_lab::prepare_ip {} {
    variable cfg
    required top; required inspected_release
    call set_context dft -rtl -design_id $cfg(ip_design_id)
    open_database
    load_libraries
    if {$cfg(input_design_id) ne ""} {
        call read_design $cfg(top) -design_id $cfg(input_design_id)
    } else {
        call read_verilog {*}[file_list rtl_files]
    }
    call set_current_design $cfg(top)
    call set_design_level physical_block
    check_ports
    hook ip_setup_hook 1
    call set_dft_specification_requirements -logic_test on
    call report_clocks
    call report_dft_signals
    call check_design_rules
    set spec [call create_dft_specification -sri_sib_list {occ edt lbist}]
    call report_config_syntax DftSpecification/LogicBist
    call report_config_syntax DftSpecification/EDT
    call report_config_syntax DftSpecification/OCC
    call report_config_data $spec
    return $spec
}
proc ::lbist_lab::ip_stage {inspect_only} {
    variable cfg
    set spec [prepare_ip]
    if {$inspect_only} {emit "IP configuration object created for inspection; hardware generation was not requested."; return}
    call read_config_data [existing_file ip_config] -in_wrapper $spec -replace
    call report_config_data $spec
    call process_dft_specification
    call extract_icl
    call write_design_import_script [file join [resolve $cfg(output)] for_synthesis.tcl] -replace
    hook post_ip_hook
}
proc ::lbist_lab::scan_stage {inspect_only} {
    variable cfg
    required top; required inspected_release
    positive_integer test_point_count
    positive_integer test_point_pattern_target
    positive_integer minimum_shift_length
    if {$cfg(test_point_dofile_form) ni {output_file positional}} {
        error "test_point_dofile_form must be output_file or positional"
    }
    call set_context dft -test_points -scan -no_rtl -design_id $cfg(scan_design_id)
    open_database
    load_libraries
    call read_verilog {*}[file_list gate_files]
    call read_design $cfg(top) -design_id $cfg(ip_design_id) -no_hdl
    call set_current_design $cfg(top)
    check_ports
    if {$cfg(functional_sdc) ne ""} {call read_sdc [existing_file functional_sdc]}
    hook scan_setup_hook 1
    set edt [select_instances $cfg(edt_module_pattern) $cfg(expected_edt_instances) EDT]
    if {$inspect_only} {
        call report_clocks
        call help add_scan_mode
        call help set_test_point_analysis_options
        emit "Gate-level design and EDT instances inspected; no scan insertion was requested."
        return
    }
    call set_test_point_types lbist_test_coverage
    call set_test_point_analysis_options -total_number $cfg(test_point_count) \
        -pattern_count_target $cfg(test_point_pattern_target) \
        -test_coverage_target $cfg(test_point_coverage_target) \
        -minimum_shift_length $cfg(minimum_shift_length)
    if {$cfg(enable_ost)} {call set_test_point_analysis_options -capture_per_cycle_observe_points on}
    call set_system_mode analysis
    call analyze_test_points
    call analyze_xbounding
    call add_scan_mode $cfg(scan_mode) -edt $edt
    call analyze_scan_chains
    set point_file [file join [resolve $cfg(output)] test_points.dofile]
    if {$cfg(test_point_dofile_form) eq "output_file"} {
        call write_test_point_dofile -replace -output_file $point_file
    } else {
        call write_test_point_dofile $point_file -replace
    }
    call insert_test_logic
    hook post_scan_hook
}
proc ::lbist_lab::fault_stage {inspect_only} {
    variable cfg
    required top; required inspected_release
    positive_integer pattern_count
    positive_integer capture_cycles
    check_ncp_weights
    if {$cfg(fault_type) ni {stuck transition}} {error "fault_type must be stuck or transition"}
    call set_context patterns -scan -design_id $cfg(fault_design_id)
    open_database
    load_libraries
    call read_design $cfg(top) -design_id $cfg(scan_design_id)
    call set_current_design $cfg(top)
    call set_current_mode $cfg(fault_mode) -type internal
    foreach tcd [file_list additional_tcd_files 1] {call read_core_descriptions $tcd}
    call import_scan_mode $cfg(scan_mode)
    set lbist [select_instances $cfg(lbist_module_pattern) $cfg(expected_lbist_instances) LogicBIST]
    call add_core_instances -instances $lbist
    if {$cfg(ncp_setup_dofile) ne ""} {call dofile [existing_file ncp_setup_dofile]}
    call set_lbist_controller_options -capture_procedures $cfg(ncp_weights)
    if {[llength $cfg(static_dft_values)]%2} {error "static_dft_values requires name/value pairs"}
    foreach {signal value} $cfg(static_dft_values) {
        call set_static_dft_signal_values $signal $value
    }
    hook fault_setup_hook 1
    call report_static_dft_signal_settings
    call report_clocks
    if {$inspect_only} {
        call help set_external_capture_options
        call help simulate_patterns
        emit "Fault-simulation inputs inspected; no fault simulation was requested."
        return
    }
    call set_system_mode analysis
    if {$cfg(ncp_testproc) ne ""} {call read_procfile [existing_file ncp_testproc]}
    call set_external_capture_options -fixed_cycles $cfg(capture_cycles)
    hook fault_analysis_hook
    call set_fault_type $cfg(fault_type)
    call add_faults -all
    call set_random_patterns $cfg(pattern_count)
    call simulate_patterns -source bist -store_patterns all
    call report_statistics -detailed_analysis
    call write_patterns [file join [resolve $cfg(output)] lbist_parallel.v] \
        -verilog -parallel -replace -parameter_list {SIM_KEEP_PATH 1}
    call write_tsdb_data -replace
    hook post_fault_hook
}
proc ::lbist_lab::patterns_stage {inspect_only} {
    variable cfg
    required top; required inspected_release
    call set_context patterns -ijtag
    open_database
    load_libraries
    call read_design $cfg(top) -design_id $cfg(fault_design_id)
    call set_current_design $cfg(top)
    hook patterns_setup_hook 1
    call report_static_dft_signal_settings
    call report_clocks
    call set_system_mode analysis
    set spec [call create_patterns_specification]
    call report_config_syntax PatternsSpecification
    call report_config_data $spec
    if {$inspect_only} {emit "Patterns specification created for inspection; no patterns were processed."; return}
    call read_config_data [existing_file patterns_config] -in_wrapper $spec -replace
    call report_config_data $spec
    call process_patterns_specification
    if {$cfg(run_simulation)} {
        set models [file_list simulation_verilog]
        set library_args {}
        foreach model $models {lappend library_args -v $model}
        foreach directory $cfg(simulation_library_dirs) {
            set directory [resolve $directory]
            if {![file isdirectory $directory]} {error "Simulation library directory is missing: $directory"}
            lappend library_args -y $directory
        }
        if {[llength $cfg(simulation_library_dirs)]} {lappend library_args -extensions v}
        call set_simulation_library_sources {*}$library_args
        call run_testbench_simulations {*}$cfg(simulator_options)
        call check_testbench_simulations -report_status
    }
    hook post_patterns_hook
}
proc ::lbist_lab::main {} {
    variable cfg; variable stage; variable site_dir; variable script_dir; variable log_handle
    set stage [env_or BIST_STAGE environment]
    set valid {environment ip_inspect ip scan_inspect scan fault_inspect fault patterns_inspect patterns}
    if {$stage ni $valid} {error "Unknown BIST_STAGE $stage; choose one of $valid"}
    set site [file normalize [env_or BIST_SITE [file join $script_dir site_setup.tcl]]]
    if {![file isfile $site]} {error "Site setup file is missing: $site"}
    set site_dir [file dirname $site]
    uplevel #0 [list source $site]
    file mkdir [resolve $cfg(output)]
    set log_path [file join [resolve $cfg(output)] ${stage}_driver.log]
    set log_handle [open $log_path w]
    emit [list PROJECT_CONFIGURATION $site]
    switch -- $stage {
        environment {inspect_environment}
        ip_inspect {ip_stage 1}
        ip {ip_stage 0}
        scan_inspect {scan_stage 1}
        scan {scan_stage 0}
        fault_inspect {fault_stage 1}
        fault {fault_stage 0}
        patterns_inspect {patterns_stage 1}
        patterns {patterns_stage 0}
    }
    emit [list DRIVER_STAGE_COMPLETED $stage]
    close $log_handle; set log_handle {}
}
if {[catch {::lbist_lab::main} message options]} {
    puts stderr "LBIST driver failed: $message"
    if {[dict exists $options -errorinfo]} {puts stderr [dict get $options -errorinfo]}
    exit 1
}
exit 0
