# Read-only commands for a session with DRC data. Use actual occurrence IDs.
report_drc_rules -fails_summary
report_clocks
# report_drc_rules S1
# report_drc_rules E5-1
# For a C6 occurrence recorded in this session:
# report_drc_rules C6-1
# analyze_drc_violation C6-1
# set_gate_report drc C6-1
# report_gates 123
# For endpoints of a confirmed driving gate:
# report_gates -endpoints -backward 456
