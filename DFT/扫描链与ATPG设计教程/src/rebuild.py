#!/usr/bin/env python3
"""Regenerate examples, references, figures, offline pages, and package checks."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]

def main():
    missing = [name for name in ['pandoc', 'inkscape'] if not shutil.which(name)]
    if missing:
        raise SystemExit('Install these commands before rebuilding: ' + ', '.join(missing))
    steps = [
        ['teaching_examples.py'],
        ['examples_hardware.py'],
        ['examples_algorithms.py'],
        ['examples_compression.py'],
        ['examples_power_diagnosis.py'],
        ['examples_overview_research.py'],
        ['build_references.py'],
        ['generate_figures.py'],
        ['generate_compression_figures.py'],
        ['validate_figures.py', '--png'],
        ['test_geometry_checks.py'],
        ['build_drawing_review.py'],
        ['render_html.py'],
        ['validate_book.py'],
        ['check_html.py'],
    ]
    runs = []
    for args in steps:
        start = time.monotonic()
        result = subprocess.run([sys.executable, str(ROOT/'src'/args[0]), *args[1:]],
                                cwd=ROOT, text=True, capture_output=True)
        runs.append({'program': args[0], 'arguments': args[1:], 'returncode': result.returncode,
                     'seconds': round(time.monotonic()-start, 3)})
        if result.returncode:
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
            raise SystemExit(result.returncode)
        print(args[0] + ': passed', flush=True)
    (ROOT/'checks/rebuild_results.json').write_text(json.dumps({'date': '2026-11-19', 'steps': runs, 'passed': True}, indent=2)+'\n')
    subprocess.run([sys.executable, str(ROOT/'src/write_package_index.py')], cwd=ROOT, check=True)
    print('Completed all examples, document exports, and package checks.')

if __name__ == '__main__':
    main()
