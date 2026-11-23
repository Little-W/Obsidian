#!/usr/bin/env python3
"""Run handbook calculations, lab checks, RTL comparisons, and document checks."""
from __future__ import annotations
from pathlib import Path
import argparse
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-rtl',action='store_true',help='Run Python-only reference cases and retain existing full RTL results.')
    args=parser.parse_args()
    checks=ROOT/'checks';checks.mkdir(exist_ok=True)
    plan=[
        ('handbook_math',ROOT,[sys.executable,'tools/handbook_math.py']),
        ('mbist_labs',ROOT/'labs/mbist_tessent',[sys.executable,'tools/run_local_checks.py']),
        ('lbist_tcl',ROOT/'labs/lbist_tessent',[sys.executable,'tools/selftest.py']),
        ('lbist_calculations',ROOT/'labs/lbist_tessent',[sys.executable,'tools/engineering_examples.py']),
        ('reference_models',ROOT/'labs/bist_reference',[sys.executable,'run_examples.py']+(['--python-only'] if args.skip_rtl else [])),
    ]
    runs=[]
    for name,cwd,command in plan:
        proc=subprocess.run(command,cwd=cwd,text=True,capture_output=True,timeout=120)
        (checks/(name+'.log')).write_text(proc.stdout+proc.stderr,encoding='utf-8')
        runs.append(dict(name=name,command=command[1:],working_directory=cwd.relative_to(ROOT).as_posix(),returncode=proc.returncode,log='checks/'+name+'.log'))
        if proc.returncode:raise SystemExit(f'Check failed: {name}; see checks/{name}.log')
        print(f'PASS {name}')
    read=lambda p:json.loads((ROOT/p).read_text())
    result=dict(status='PASS',scope='Executed Python, Tcl driver checks, and independent teaching RTL; commercial Tessent not executed',commercial_tessent='not_run',reference_mode='python_only' if args.skip_rtl else 'full',runs=runs,handbook_calculations=read('checks/handbook_math.json')['check_count'],mbist=read('labs/mbist_tessent/checks/verification.json'),lbist_driver=read('labs/lbist_tessent/results/driver_selftest.json'),reference=read('labs/bist_reference/'+('results_python' if args.skip_rtl else 'results')+'/summary.json'))
    (checks/'verification_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    doc=subprocess.run([sys.executable,'tools/check_handbook.py'],cwd=ROOT,text=True,capture_output=True,timeout=60)
    (checks/'document_checks.log').write_text(doc.stdout+doc.stderr,encoding='utf-8')
    if doc.returncode:raise SystemExit('Document checks failed; see checks/document_checks.json')
    result['documents']=read('checks/document_checks.json')
    (checks/'verification_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS document_checks')
    print('PASS all requested checks')


if __name__=='__main__':main()
