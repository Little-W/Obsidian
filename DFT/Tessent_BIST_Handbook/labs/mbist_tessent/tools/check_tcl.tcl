# Check Tcl lexical completeness without evaluating Tessent commands.
if {[llength $argv] == 0} {
    puts stderr "Usage: tclsh tools/check_tcl.tcl file.tcl ..."
    exit 2
}
set failed 0
foreach path $argv {
    if {[catch {
        set stream [open $path r]
        set content [read $stream]
        close $stream
    } reason]} {
        puts stderr "$path: $reason"
        set failed 1
        continue
    }
    if {![info complete $content]} {
        puts stderr "$path: incomplete Tcl script"
        set failed 1
    } else {
        puts "$path: complete"
    }
}
exit $failed
