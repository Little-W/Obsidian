# Exclude known scan-resource instruments from test point insertion.
# Replace the module patterns with names confirmed by get_name_list/get_instances.
foreach pattern {*_tessent_lbist *_edt_lbist_* *_tessent_occ_*} {
    set objects [get_instances -of_module $pattern]
    if {[llength [get_name_list $objects]]} {add_notest_points $objects}
}
# Add project-specific nonscan, black-box, reset, and clock-gating settings here.
