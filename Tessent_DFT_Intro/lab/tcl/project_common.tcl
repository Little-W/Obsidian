# Run from Tessent Shell. Each stage uses a fresh invocation.
namespace eval lab {
    variable root [file dirname [file dirname [file normalize [info script]]]]
}
proc lab::config {} {
    variable root
    if {![info exists ::env(DFT_PROJECT)] || $::env(DFT_PROJECT) eq ""} {
        error "Set DFT_PROJECT to the absolute path of your project Tcl file"
    }
    set path [file normalize $::env(DFT_PROJECT)]
    if {![file isfile $path]} {error "Missing project configuration: $path"}
    set cfg [source $path]
    foreach key {top run_root clock reset_n scan_enable scan_design_id scan_mode chains libraries scan_input} {
        if {![dict exists $cfg $key] || [dict get $cfg $key] eq ""} {error "Missing configuration key: $key"}
    }
    set dir [file dirname $path]
    foreach key {run_root scan_input} {
        dict set cfg $key [file normalize [file join $dir [dict get $cfg $key]]]
    }
    set libs {}
    foreach item [dict get $cfg libraries] {
        lappend libs [file normalize [file join $dir $item]]
    }
    dict set cfg libraries $libs
    set chains [dict get $cfg chains]
    if {![string is integer -strict $chains] || $chains < 1} {error "chains must be a positive integer"}
    return $cfg
}
proc lab::require_files {paths} {
    foreach path $paths {
        if {![file isfile $path] || ![file readable $path]} {error "Unreadable input: $path"}
    }
}
proc lab::require_commands {commands} {
    foreach c $commands {
        if {![llength [info commands ::$c]]} {error "Missing Tessent command '$c'; launch this stage in Tessent Shell"}
    }
}
proc lab::load_libraries {cfg} {
    foreach path [dict get $cfg libraries] {read_cell_library $path}
}
proc lab::write_text {path data} {
    set fh [open $path w]
    try {puts $fh $data} finally {close $fh}
}
