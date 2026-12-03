# Copy this file and point paths at your mapped design and technology library.
# Relative paths are resolved from this configuration file's location.
return [dict create \
    top dft_demo_top \
    run_root ../runs/flat_demo \
    clock clk \
    reset_n rst_n \
    scan_enable scan_en \
    scan_design_id scan_gate \
    scan_mode flat_scan \
    chains 2 \
    libraries [list ./technology/example.tcelllib] \
    scan_input ./mapped/dft_demo_top.v]
