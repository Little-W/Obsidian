"""Inventory declared Tcl procs and PDL iProcs in a generated TSDB directory.

The output lists declarations and hashes. It does not infer their arguments,
execute PDL, or interpret tool-specific configuration attributes.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

DECLARATION=re.compile(r'^[ \t]*(proc|iProc)[ \t]+([^\s{}]+)',re.MULTILINE)
SUFFIXES={'.tcl','.dofile','.pdl','.sdc'}

def inspect(root: Path):
    if not root.is_dir():
        raise ValueError(f'Input directory does not exist: {root}')
    results=[]
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        raw=path.read_bytes()
        text=raw.decode('utf-8',errors='replace')
        declarations=[{'kind':m.group(1),'name':m.group(2),'line':text.count('\n',0,m.start())+1}
                      for m in DECLARATION.finditer(text)]
        results.append({'path':str(path.relative_to(root)),'sha256':hashlib.sha256(raw).hexdigest(),
                        'declarations':declarations})
    return {'root':str(root.resolve()),'file_count':len(results),'files':results,
            'scope':'Declaration inventory only; not a Tcl or PDL semantic parser'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report=inspect(args.root)
    data=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(data)
    print(data,end='')

if __name__=='__main__':main()
