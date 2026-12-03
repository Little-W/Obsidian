#!/usr/bin/env python3
"""Check the tutorial drivers against controlled Tcl command doubles."""
from pathlib import Path
import json
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TCL = ROOT / 'tcl'

MOCK = r"""
set trace {}
set tcl_dir [lindex $argv 0]
set stage [lindex $argv 1]
set failure [lindex $argv 2]
proc note {name args} {
    lappend ::trace [linsert $args 0 $name]
    if {$name eq $::failure} {error "Injected failure: $name"}
    switch -- $name {
        set_tsdb_output_directory {file mkdir [lindex $args 0]}
        report_drc_rules - report_scan_chains - report_scan_cells - report_statistics {
            set n [lsearch -exact $args >]
            if {$n != -1} {
                set f [open [lindex $args [expr {$n + 1}]] w]
                puts $f "Tcl command double: $name"
                close $f
            }
        }
        write_design - write_patterns {
            set f [open [lindex $args 0] w]
            puts $f "Tcl command double: $name"
            close $f
        }
    }
}
foreach name {
    set_context set_tsdb_output_directory read_cell_library read_verilog
    set_current_design add_clocks add_input_constraints set_scan_signals set_system_mode
    report_drc_rules add_scan_mode analyze_scan_chains report_scan_chains insert_test_logic
    report_scan_cells write_design open_tsdb read_design set_current_mode import_scan_mode
    set_fault_type add_faults create_patterns report_statistics write_tsdb_data write_patterns
} {
    proc $name args [format {note %s {*}$args} $name]
}
if {$failure eq "missing_scan_command"} {rename insert_test_logic {}}
set rc [catch {source [file join $tcl_dir $stage]} detail]
puts "RESULT|$rc|$detail"
foreach item $trace {puts "TRACE|[join $item |]"}
"""

def invoke(script, args, cfg=None):
    env = os.environ.copy()
    if cfg:
        env['DFT_PROJECT'] = str(cfg)
    else:
        env.pop('DFT_PROJECT', None)
    return subprocess.run(['tclsh', str(script), *map(str, args)], env=env,
                          text=True, capture_output=True, check=True, timeout=10)

def main():
    results = {}
    with tempfile.TemporaryDirectory(prefix='tessent_dft_') as tmp:
        base = Path(tmp)
        mock = base / 'driver.tcl'
        mock.write_text(MOCK)
        config = base / 'project.tcl'
        libs = ('test library.tcelllib', 'extra.tcelllib')
        for name in (*libs, 'tiny gate.v'):
            (base / name).write_text('// Tcl tests only\n')

        def setup(path, *, top='dft_demo_top', chains='2', net='tiny gate.v'):
            config.write_text(
                f'return [dict create top {top} run_root {{{path}}} clock clk reset_n rst_n '
                f'scan_enable scan_en scan_design_id scan_gate scan_mode flat_scan chains {chains} '
                f'libraries {{ {{{libs[0]}}} {libs[1]} }} scan_input {{{net}}}]\n')

        def drive(name, stage, failure='', error=None):
            stdout = invoke(mock, [TCL, stage, failure], config).stdout
            assert f'RESULT|{int(bool(error))}|' in stdout, stdout
            if error:
                assert error in stdout, stdout
            calls = [line.split('|')[1:] for line in stdout.splitlines() if line.startswith('TRACE|')]
            results[name] = len(calls)
            return calls

        scanner = '10_flat_scan.tcl'
        atpg = '20_flat_atpg.tcl'
        setup('success run')
        assert 'Input file check passed' in invoke(TCL / '00_environment.tcl', [], config).stdout
        results['environment_inputs'] = 1
        missing = subprocess.run(['tclsh', str(TCL / '00_environment.tcl')],
                                 env={k:v for k,v in os.environ.items() if k != 'DFT_PROJECT'},
                                 capture_output=True, text=True)
        assert missing.returncode != 0 and 'Set DFT_PROJECT' in missing.stderr
        results['environment_missing_config'] = 1

        calls = drive('scan_success', scanner)
        assert [c[0] for c in calls] == [
            'set_context','set_tsdb_output_directory','read_cell_library','read_cell_library',
            'read_verilog','set_current_design','add_clocks','add_input_constraints',
            'set_scan_signals','set_system_mode','report_drc_rules','add_scan_mode',
            'analyze_scan_chains','report_scan_chains','insert_test_logic','report_scan_chains',
            'report_scan_cells','write_design'
        ]
        assert ['add_clocks', '0', 'clk'] in calls
        assert ['add_scan_mode', 'flat_scan', '-type', 'unwrapped', '-chain_count', '2'] in calls
        assert ['insert_test_logic', '-write_in_tsdb', 'on'] in calls
        assert str(base / libs[0]) in calls[2]
        run = base / 'success run'
        assert (run / 'scan' / 'complete.txt').read_text().strip() == 'dft_demo_top scan_gate flat_scan'

        calls = drive('atpg_success', atpg)
        ids = [c[0] for c in calls]
        assert ids == ['set_context','set_tsdb_output_directory','open_tsdb','read_cell_library',
                       'read_cell_library','read_design','set_current_design','set_current_mode',
                       'import_scan_mode','add_input_constraints','set_system_mode','report_drc_rules',
                       'set_fault_type','add_faults','create_patterns','report_statistics',
                       'write_tsdb_data','write_patterns','write_patterns','write_patterns']
        assert ['read_design','dft_demo_top','-design_id','scan_gate'] in calls
        assert ['import_scan_mode','flat_scan'] in calls
        assert ['set_current_mode','flat_stuck_at'] in calls
        assert ['set_fault_type','stuck'] in calls and ['add_faults','-all'] in calls
        for item in ('stuck_serial.v','stuck_parallel.v','stuck.stil','statistics.rpt'):
            assert (run/'stuck_at'/item).is_file(), item

        assert not drive('scan_no_overwrite', scanner, error='Choose a new run_root')
        assert not drive('atpg_no_overwrite', atpg, error='ATPG output already exists')
        setup('success run', top='different_top')
        assert not drive('atpg_project_mismatch', atpg, error='Scan receipt and TSDB must match')
        setup('bad drc')
        calls = drive('scan_drc_stops_insertion', scanner, 'set_system_mode', 'Injected failure')
        assert 'report_drc_rules' in [c[0] for c in calls]
        assert 'insert_test_logic' not in [c[0] for c in calls]
        assert not (base/'bad drc'/'scan'/'complete.txt').exists()
        setup('bad atpg')
        drive('scan_for_atpg_drc_test', scanner)
        calls = drive('atpg_drc_stops_generation', atpg, 'set_system_mode', 'Injected failure')
        assert 'create_patterns' not in [c[0] for c in calls]
        setup('no previous run')
        assert not drive('atpg_missing_scan_run', atpg, error='Unreadable input')
        setup('missing source', net='missing.v')
        assert not drive('scan_missing_mapped_netlist', scanner, error='Unreadable input')
        setup('bad chains', chains='0')
        assert not drive('scan_invalid_chain_count', scanner, error='chains must be a positive integer')
        setup('not Tessent')
        assert not drive('scan_missing_command', scanner, 'missing_scan_command', 'Missing Tessent command')

        syntax = base / 'syntax.tcl'
        syntax.write_text('''
foreach path $argv {
    set f [open $path r]
    set script [read $f]
    close $f
    if {![info complete $script]} {error "Incomplete Tcl: $path"}
}
''')
        scripts = sorted(TCL.glob('*.tcl')) + sorted((ROOT/'config').glob('*.tcl'))
        invoke(syntax, scripts)
        report = dict(status='PASS', checks=len(results), complete_tcl_files=len(scripts),
                      cases=results, commercial_tessent_executed=False)
    (ROOT/'results'/'tcl_driver_checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
