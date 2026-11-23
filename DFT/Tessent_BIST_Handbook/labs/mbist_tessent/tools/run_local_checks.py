#!/usr/bin/env python3
"""Run the reproducible Python examples and Tcl lexical checks."""
from __future__ import annotations
import json
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    checks = ROOT / 'checks'
    checks.mkdir(parents=True, exist_ok=True)
    if shutil.which('tclsh') is None:
        raise SystemExit('tclsh is required to run the complete local check set')
    jobs = [
        ('march', [sys.executable, 'tools/march_reference.py', '--depth', '16', '--width', '8', '--out', 'results/march']),
        ('greedy', [sys.executable, 'tools/grouping_demo.py', 'examples/memories.csv', '--method', 'greedy', '--out', 'results/greedy']),
        ('exact', [sys.executable, 'tools/grouping_demo.py', 'examples/memories.csv', '--method', 'exact', '--out', 'results/exact']),
        ('editor', [sys.executable, 'tools/config_steps.py', 'examples/auto_synthetic.dft_spec', 'results/exact/steps_plan.json', 'results/exact/exact_steps.dft_spec']),
        ('selftest', [sys.executable, 'tools/selftest.py']),
        ('calculations', [sys.executable, 'tools/handbook_calculations.py']),
        ('tcl', ['tclsh', 'tools/check_tcl.tcl', 'scripts/site_setup.tcl', 'scripts/grouping_defaults.tcl', 'scripts/inspect_environment.tcl', 'scripts/run_mbist.tcl', 'tools/check_tcl.tcl', 'results/greedy/controller_boundaries.tcl', 'results/exact/controller_boundaries.tcl']),
    ]
    records = []
    for name, argv in jobs:
        result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
        log = checks / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        records.append({'name': name, 'command': argv, 'returncode': result.returncode, 'log': str(log.relative_to(ROOT))})
        if result.returncode:
            print(result.stdout + result.stderr, file=sys.stderr)
            raise SystemExit(result.returncode)
    summary = {
        'python_version': platform.python_version(),
        'commands': records,
        'passed': all(r['returncode'] == 0 for r in records),
        'selftest_methods': int(re.search(r'Ran (\d+) tests', (checks / 'selftest.log').read_text()).group(1)),
        'single_bit_fault_instances': 512,
        'independent_exact_partition_comparisons': 20,
        'tcl_lexical_files': 7,
        'tcl_check_scope': 'info complete; generated label serialization checked with a local Tcl procedure',
        'tessent_execution': 'not_run',
        'handbook_calculations': json.loads((checks / 'handbook_calculations.json').read_text()),
        'march': json.loads((ROOT / 'results/march/summary.json').read_text()),
        'greedy': json.loads((ROOT / 'results/greedy/summary.json').read_text()),
        'exact': json.loads((ROOT / 'results/exact/summary.json').read_text()),
    }
    (checks / 'verification.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ('passed', 'selftest_methods', 'single_bit_fault_instances', 'independent_exact_partition_comparisons', 'tcl_lexical_files', 'tessent_execution')}, indent=2))


if __name__ == '__main__':
    main()
