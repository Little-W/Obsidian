#!/usr/bin/env python3
"""复查手册结构、链接、插图和两套 Tcl 流程。"""
from pathlib import Path
import json
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def check_examples(file, raw):
    examples = 0
    row_count = 0
    for block in re.finditer(r"(?ms)^\x60{3}(?:tcl|bash)\n(.*?)^\x60{3}[ \t]*$", raw):
        parts = raw[block.end():].split("\n\n", 3)
        assert parts[0:2] == ["", "**逐条解析**（行号从本代码块第一行开始）"], file
        actual = [
            (int(a), int(b) if b else int(a))
            for a, b in re.findall(r"(?m)^\| (\d+)(?:–(\d+))? \|", parts[2])
        ]
        expected = []
        continuing = False
        for i, line in enumerate(block[1].splitlines(), 1):
            if continuing:
                previous, _ = expected[-1]
                expected[-1] = previous, i
            elif line.strip() not in ("", "}", "]") and not line.lstrip().startswith("#"):
                expected.append((i, i))
            continuing = bool(expected) and line.rstrip().endswith(chr(92)) and not line.lstrip().startswith("#")
        assert actual == expected, (file, actual, expected)
        examples += 1
        row_count += len(actual)
    return examples, row_count


def verify():
    toc = (ROOT/"README.md").read_text()
    chapters = sorted((ROOT/"docs").glob("*.md"))
    assert [f.name[:2] for f in chapters] == [f"{i:02}" for i in range(1, 19)]
    docs = sorted(ROOT.rglob("*.md"))
    links = examples = rows = 0
    for file in docs:
        raw = file.read_text()
        assert not re.search(r"照片|截图|外部资料|https?://|ADC_DIGITAL|ADC_CHIP|lab/production/tcl/", raw), file
        if file in chapters:
            assert "docs/"+file.name in toc, file
        prose = re.sub(r"(?ms)^\x60{3}[^\n]*\n.*?^\x60{3}[ \t]*$", "", raw)
        assert len(re.findall(r"(?m)^# ", prose)) == 1, file
        assert (raw.count(chr(96)*3) % 2) == 0, file
        for link in re.findall(r"\]\(([^()\n]+)\)", raw):
            path = (file.parent/link).resolve()
            assert path.is_relative_to(ROOT) and path.is_file(), (file, link)
            links += 1
        n, m = check_examples(file, raw)
        examples += n
        rows += m

    scripts = sorted(ROOT.rglob("*.tcl"))
    comments = {}
    for file in scripts:
        lines = file.read_text().splitlines()
        summary = sum(1 for line in lines if line.lstrip().startswith("#") and re.search(r"[\u4e00-\u9fff]", line))
        assert summary >= 3, file
        comments[file.relative_to(ROOT).as_posix()] = summary

    figures = sorted((ROOT/"figures").glob("*.svg"))
    assert len(figures) == 8
    for fig in figures:
        assert ET.parse(fig).getroot().tag.endswith("svg")
        assert fig.with_suffix(".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "两遍插入与两次综合" in (ROOT/"figures/06_production_flow.svg").read_text()

    def test(path):
        return json.loads(subprocess.run(["python3", str(ROOT/path)], cwd=ROOT,
                                        capture_output=True, text=True, check=True, timeout=60).stdout)

    model = test("lab/tools/scan_model.py")
    flat = test("lab/tools/check_tcl_driver.py")
    flow = test("lab/production/tests/test_flow.py")
    assert model["status"] == "PASS" and model["shift_cases"] == 256 and model["detected"] == 8
    assert flat["status"] == "PASS" and flat["checks"] == 14
    assert flow["status"] == "PASS" and flow["case_count"] == 34
    return dict(status="PASS", chapters=len(chapters), markdown_files=len(docs),
                local_links=links, example_blocks=examples, example_rows=rows,
                annotated_tcl_files=len(comments), chinese_comment_lines=sum(comments.values()),
                svg_png_pairs=len(figures), flat_tcl_tests=flat["checks"], industrial_flow_tests=flow["case_count"],
                scan_model_shift_cases=model["shift_cases"], commercial_tessent_executed=False,
                design_compiler_executed=False, tcl_chinese_comment_counts=comments)


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
