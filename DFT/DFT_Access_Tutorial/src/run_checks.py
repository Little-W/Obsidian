"""Run all delivered protocol, procedure, and document checks."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    commands = [
        ("protocol_models", [sys.executable, "src/run_examples.py"]),
        ("pdl_teaching_procedures", ["tclsh", "src/check_pdl_examples.tcl"]),
        ("documents_and_figures", [sys.executable, "src/check_documents.py"]),
    ]
    results = []
    for name, command in commands:
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
        print(result.stdout.rstrip())
        results.append({"name":name, "passed":True, "output":result.stdout.strip()})
    (ROOT / "checks" / "run_checks_results.json").write_text(json.dumps(
        {"passed":True, "checks":results}, ensure_ascii=False, indent=2)+'\n')
    print("All delivered checks passed")


if __name__ == "__main__":
    main()
