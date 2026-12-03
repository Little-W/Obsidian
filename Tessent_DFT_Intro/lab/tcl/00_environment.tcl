source [file join [file dirname [info script]] project_common.tcl]
set cfg [lab::config]
lab::require_files [concat [dict get $cfg libraries] [list [dict get $cfg scan_input]]]
puts "Project: [dict get $cfg top]"
puts "Input: [dict get $cfg scan_input]"
puts "Run directory: [dict get $cfg run_root]"
puts "Scan mode: [dict get $cfg scan_mode]"
puts "Input file check passed"
