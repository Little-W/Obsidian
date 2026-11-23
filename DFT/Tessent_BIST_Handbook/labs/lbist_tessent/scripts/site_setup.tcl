# Project inputs for the handbook driver. Paths are relative to this file.
namespace eval ::lbist_lab {
    variable cfg
    array set cfg {
        top                       {}
        tsdb                      ../run/tsdb
        output                    ../run
        input_design_id           rtl1
        ip_design_id              rtl_lbist
        scan_design_id            gate_scan
        fault_design_id           gate_lbist
        fault_mode                lbist_sa
        scan_mode                 lbist_chains
        libraries                 {}
        rtl_files                 {}
        gate_files                {}
        functional_sdc            {}
        ip_config                 {}
        patterns_config           {}
        ip_setup_hook             {}
        scan_setup_hook           {}
        fault_setup_hook          {}
        fault_analysis_hook       {}
        patterns_setup_hook       {}
        post_ip_hook              {}
        post_scan_hook            {}
        post_fault_hook           {}
        post_patterns_hook        {}
        additional_tcd_files      {}
        ncp_setup_dofile           {}
        ncp_testproc               {}
        ncp_weights               {}
        capture_cycles            8
        pattern_count             256
        fault_type                stuck
        edt_module_pattern        *_edt_lbist_*
        lbist_module_pattern      *_tessent_lbist
        expected_edt_instances    1
        expected_lbist_instances  1
        required_ports            {}
        test_point_count          32
        test_point_pattern_target 1024
        test_point_coverage_target 95
        test_point_dofile_form     output_file
        minimum_shift_length      64
        enable_ost                0
        static_dft_values         {ltest_en 1 int_ltest_en 1 ext_ltest_en 0 control_test_point_en 1 observe_test_point_en 1 x_bounding_en 1}
        run_simulation            0
        simulation_verilog        {}
        simulation_library_dirs   {}
        simulator_options         {}
        inspected_release         {}
    }
}
# Set the values above in a project copy. The stage-specific hooks contain the
# clock, reset, access, and library settings checked against the installed release.
