#!/usr/bin/env tclsh
# Check the tutorial's Tcl syntax and the order of recorded PDL commands.

set tutorial_root [file normalize [file join [file dirname [info script]] ..]]
set tutorial_file [file join $tutorial_root 07_ICL与PDL描述方法.md]
set input_file [open $tutorial_file r]
fconfigure $input_file -encoding utf-8
set document [read $input_file]
close $input_file

set blocks {}
set current_block ""
set in_block 0
foreach line [split $document \n] {
    if {!$in_block && $line eq "```tcl"} {
        set in_block 1
        set current_block ""
    } elseif {$in_block && $line eq "```"} {
        if {![info complete $current_block]} {
            error "Incomplete Tcl block in the tutorial"
        }
        lappend blocks $current_block
        set in_block 0
    } elseif {$in_block} {
        append current_block $line \n
    }
}
if {$in_block || [llength $blocks] != 4} {
    error "Expected four complete Tcl blocks"
}

set recorded_operations {}
set declared_level ""
set declared_module ""

proc iPDLLevel {level version_option version} {
    global declared_level
    if {$level != 0 || $version_option ne "-version" || $version ne "STD_1687_2014"} {
        error "Unexpected PDL level declaration"
    }
    set declared_level $level
}

proc iProcsForModule {module_name} {
    global declared_module
    if {$module_name ne "MbistAccess"} {
        error "Unexpected instrument module"
    }
    set declared_module $module_name
}

proc iProc {procedure_name arguments body} {
    proc $procedure_name $arguments $body
}

proc iWrite {register_name value} {
    global recorded_operations
    if {$register_name ne "CTRL" || ![string is integer -strict $value]
        || $value < 0 || $value > 255} {
        error "Unexpected teaching write operation"
    }
    lappend recorded_operations [list write $register_name $value]
}

proc iRead {register_name expected} {
    global recorded_operations
    if {$register_name ne "STATUS" || ![regexp {^0b[01Xx]{8}$} $expected]} {
        error "Unexpected teaching read operation"
    }
    lappend recorded_operations [list read $register_name $expected]
}

proc iApply {} {
    global recorded_operations
    lappend recorded_operations apply
}

proc iRunLoop {cycles clock_option} {
    global recorded_operations
    if {![string is integer -strict $cycles] || $cycles <= 0 || $clock_option ne "-tck"} {
        error "Unexpected teaching clock request"
    }
    lappend recorded_operations [list clocks $cycles $clock_option]
}

foreach block $blocks {
    uplevel #0 $block
}

if {$declared_level ne "0" || $declared_module ne "MbistAccess"} {
    error "Missing instrument procedure declarations"
}

set recorded_operations {}
ConfigureAndStart
CheckCompleted
set expected_operations [list \
    [list write CTRL 0x24] apply \
    [list write CTRL 0x25] apply \
    [list read STATUS 0bXXXX1010] apply]
if {$recorded_operations ne $expected_operations} {
    error "Instrument command order does not match the tutorial"
}

set report [join [list \
    "PDL teaching example check: PASS" \
    "Tcl code blocks checked: [llength $blocks]" \
    "Instrument procedures executed: ConfigureAndStart, CheckCompleted" \
    "Recorded operations: $recorded_operations" \
    "Scope: Tcl parsing and recorded command order."] \n]
file mkdir [file join $tutorial_root checks]
set output_file [open [file join $tutorial_root checks pdl_examples.txt] w]
fconfigure $output_file -encoding utf-8
puts $output_file $report
close $output_file
puts $report
