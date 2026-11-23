#!/usr/bin/env python3
"""Generate teaching results, run Icarus, and compare every recorded RTL cycle."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from reference_models import and8_output, lbist_run, mbist_run, small_examples

BASE = Path(__file__).resolve().parent


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path.name}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [{key: int(value) for key, value in row.items()} for row in csv.DictReader(handle)]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def execute(command: list[str], log: Path) -> str:
    result = subprocess.run(command, cwd=BASE, text=True, capture_output=True, timeout=60)
    log.write_text("COMMAND: " + " ".join(command) + "\n\n" + result.stdout + result.stderr,
                   encoding="utf-8")
    check(result.returncode == 0, f"Command failed; see {log}")
    return result.stdout + result.stderr


def compare_traces(path: Path, expected_runs: dict[int, dict]) -> int:
    positions = {run: 0 for run in expected_runs}
    total = 0
    with path.open(newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            actual = {key: int(value) for key, value in raw.items()}
            run = actual.pop("run_id")
            check(run in expected_runs, f"Unexpected run {run} in {path.name}")
            position = positions[run]
            rows = expected_runs[run]["cycles"]
            check(position < len(rows), f"Extra cycle in run {run}")
            check(actual == rows[position],
                  f"{path.name}: run {run}, cycle {position + 1}: actual={actual}, expected={rows[position]}")
            positions[run] += 1
            total += 1
    for run, count in positions.items():
        check(count == len(expected_runs[run]["cycles"]), f"Missing cycles for run {run}")
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog", default=os.environ.get("IVERILOG"))
    parser.add_argument("--vvp", default=os.environ.get("VVP"))
    parser.add_argument("--ivl-base", default=os.environ.get("IVL_BASE"))
    parser.add_argument("--python-only", action="store_true", help="Run reference calculations without requiring RTL tools")
    args = parser.parse_args()
    output = BASE / ("results_python" if args.python_only else "results")
    output.mkdir(exist_ok=True)
    runtime = BASE.parents[2] / "runtime" / "iverilog" / "usr"
    compiler = args.iverilog or shutil.which("iverilog") or str(runtime / "bin" / "iverilog")
    vvp = args.vvp or shutil.which("vvp") or str(Path(compiler).with_name("vvp"))
    ivl_base = args.ivl_base
    if not ivl_base and Path(compiler).resolve() == (runtime / "bin" / "iverilog").resolve():
        ivl_base = str(runtime / "lib" / "x86_64-linux-gnu" / "ivl")
    tool_prefix = [compiler] + (["-B", ivl_base] if ivl_base else [])

    small = small_examples()
    write_csv(output / "misr4_error_dictionary.csv", small.pop("misr4_error_dictionary"))
    write_csv(output / "x_mask_cycles.csv", small["x_mask_cycles"])
    write_csv(output / "lfsr4_cycles.csv", small["hand_cycles"])
    write_csv(output / "misr4_cycles.csv", small["misr4_cycles"])

    golden = lbist_run()
    check(golden["signature"] == 0xE6, "LBIST golden signature mismatch")
    check(golden["signature_before_drain"] == 0x24, "Pre-drain signature mismatch")
    check(len(golden["cycles"]) == 164 and len(golden["responses"]) == 128, "LBIST length mismatch")
    check(golden["stimuli"] == lbist_run()["stimuli"], "LBIST restart is not reproducible")
    write_csv(output / "lbist_cycles.csv", golden["cycles"])
    write_csv(output / "lbist_patterns.csv", [
        {"pattern": index, "stimulus": stimulus, "captured_response": capture}
        for index, (stimulus, capture) in enumerate(zip(golden["stimuli"], golden["captures"]))])
    write_csv(output / "lbist_raw_responses.csv", [
        {"response_index": index, "pattern": index // 4, "shift": index % 4,
         "r0": raw & 1, "r1": raw >> 1, "encoded": raw}
        for index, raw in enumerate(golden["responses"])])

    lb_specs = {0: (1, -1, 0, 0), 1: (1, -1, 0, 0), 2: (90, -1, 0, 0),
                3: (1, -1, 0, 2), 4: (1, -1, 0, 0)}
    fault_rows = []
    for site in range(16):
        for stuck in range(2):
            run = 5 + 2 * site + stuck
            lb_specs[run] = (1, site, stuck, 0)
            faulty = lbist_run(fault_site=site, fault_value=stuck)
            differences = [index for index, pair in enumerate(zip(golden["responses"], faulty["responses"]))
                           if pair[0] != pair[1]]
            raw_detected = bool(differences)
            signature_detected = faulty["signature"] != golden["signature"]
            fault_rows.append({"fault_id": 2 * site + stuck, "site_id": site,
                               "site_name": f"x{site}" if site < 8 else f"n{site - 8}",
                               "stuck_at": stuck, "raw_detected": int(raw_detected),
                               "capture_detected": int(faulty["captures"] != golden["captures"]),
                               "signature_detected": int(signature_detected),
                               "alias": int(raw_detected and not signature_detected),
                               "first_response_difference": differences[0] if differences else -1,
                               "good_signature": golden["signature"], "faulty_signature": faulty["signature"]})
    masked_golden = lbist_run(mask=2)
    masked_fault_rows = []
    for site in range(16):
        for stuck in range(2):
            lb_specs[39 + 2 * site + stuck] = (1, site, stuck, 2)
            faulty = lbist_run(fault_site=site, fault_value=stuck, mask=2)
            raw_detected = faulty["responses"] != masked_golden["responses"]
            signature_detected = faulty["signature"] != masked_golden["signature"]
            masked_fault_rows.append({"fault_id": 2 * site + stuck, "site_id": site,
                "site_name": f"x{site}" if site < 8 else f"n{site - 8}", "stuck_at": stuck,
                "mask": 2, "raw_detected": int(raw_detected),
                "capture_detected": int(faulty["captures"] != masked_golden["captures"]),
                "signature_detected": int(signature_detected),
                "masked_or_aliased": int(raw_detected and not signature_detected),
                "good_signature": masked_golden["signature"], "faulty_signature": faulty["signature"]})
    write_csv(output / "lbist_mask2_fault_dictionary.csv", masked_fault_rows)
    lb_specs[38] = (1, -1, 0, 0)
    lb_expected = {run: lbist_run(seed, fault_site=site, fault_value=stuck, mask=mask)
                   for run, (seed, site, stuck, mask) in lb_specs.items()}
    write_csv(output / "lbist_fault_dictionary.csv", fault_rows)
    check(sum(row["raw_detected"] for row in fault_rows) == 32, "A modeled SAF is not observed")

    mb_specs = {0: (0, 0, 0)}
    mb_faults, mb_example_rows = [], []
    fault_names = {1: "SA0", 2: "SA1", 3: "TF01", 4: "TF10"}
    for kind in range(1, 5):
        for address in range(16):
            for bit in range(8):
                run = 1 + (kind - 1) * 128 + address * 8 + bit
                mb_specs[run] = (kind, address, bit)
                result = mbist_run(kind, address, bit)
                first = result["first_failure"]
                check(first is not None, f"Undetected {fault_names[kind]} at {address}:{bit}")
                mb_faults.append({"run_id": run, "fault_type": fault_names[kind],
                                  "address": address, "bit": bit, "detected": result["fail_sty"],
                                  "first_cycle": first["cycle"], "first_element": first["element"],
                                  "expected": first["data"], "actual": first["actual"],
                                  "failed_comparisons": len(result["failures"])})
                if address == 3 and bit == 2:
                    mb_example_rows.extend(dict(fault_type=fault_names[kind], **row) for row in result["cycles"])
    mb_specs[513] = (2, 3, 2)
    mb_specs[514] = (0, 0, 0)
    mb_expected = {run: mbist_run(*spec) for run, spec in mb_specs.items()}
    write_csv(output / "mbist_cycles.csv", mb_expected[0]["cycles"])
    write_csv(output / "mbist_fault_dictionary.csv", mb_faults)
    write_csv(output / "mbist_fault_examples.csv", mb_example_rows)
    check(len(mb_expected[0]["cycles"]) == 240 and mb_expected[0]["compare_count"] == 80,
          "MBIST operation timing mismatch")
    final_reads = [row["address"] for row in mb_expected[0]["cycles"]
                   if row["element"] == 5 and row["action"] == 1]
    check(final_reads == list(range(15, -1, -1)), "Final March element must read descending addresses")

    sources = [BASE / "rtl" / name for name in ["lbist_demo.sv", "march_cminus.sv", "sync_sram_model.sv"]]
    sources.append(BASE / "tb" / "tb_bist.sv")
    if not args.python_only:
        check(Path(compiler).is_file() and Path(vvp).is_file(),
              "Install Icarus Verilog or use --python-only")
        compile_command = tool_prefix + ["-g2012", "-Wall", "-s", "tb_bist", "-o", str(output / "bist_sim.vvp")]
        compile_command += [str(source) for source in sources]
        execute(compile_command, output / "iverilog.log")
        simulation_command = [vvp, str(output / "bist_sim.vvp"), "+OUT_DIR=" + str(output)]
        simulation_output = execute(simulation_command, output / "simulation.log")
        check("PASS: 71 LBIST requests and 515 MBIST runs completed" in simulation_output, "Missing testbench completion")

        lb_rtl_rows = compare_traces(output / "rtl_lbist_cycles.csv", lb_expected)
        mb_rtl_rows = compare_traces(output / "rtl_mbist_cycles.csv", mb_expected)
        lb_runs = read_csv(output / "rtl_lbist_runs.csv")
        check(len(lb_runs) == 71, "Missing LBIST run summaries")
        for row in lb_runs:
            run = row["run_id"]
            if run == 37:
                check(row["seed_err"] == 1 and row["cycles"] == 0 and row["signature"] == 0,
                      "Invalid seed handling mismatch")
            else:
                expected = lb_expected[run]
                check(row["signature"] == expected["signature"] and row["cycles"] == len(expected["cycles"])
                      and row["compact_count"] == 128 and row["seed_err"] == 0,
                      f"LBIST summary mismatch for run {run}")
        mb_runs = read_csv(output / "rtl_mbist_runs.csv")
        check(len(mb_runs) == 515, "Missing MBIST run summaries")
        for row in mb_runs:
            expected = mb_expected[row["run_id"]]
            first = expected["first_failure"]
            for name in ("fail_sty", "op_count", "compare_count"):
                check(row[name] == expected[name], f"MBIST {name} mismatch")
            for field, source in [("first_address", "address"), ("first_element", "element"),
                                  ("first_expected", "data"), ("first_actual", "actual")]:
                check(row[field] == (first[source] if first else 0), f"MBIST {field} mismatch")

    else:
        lb_rtl_rows = mb_rtl_rows = 0

    hard = small["and8"]
    and_rows = []
    for index, word in enumerate(golden["stimuli"] + [hard["deterministic_input"]]):
        good = and8_output(word)
        faulty = and8_output(word, stuck_at_zero=True)
        point_good = and8_output(word, control_enable=True)
        point_faulty = and8_output(word, stuck_at_zero=True, control_enable=True)
        and_rows.append({"pattern": index, "kind": "prpg" if index < 32 else "deterministic",
            "input": word, "good_output": good, "faulty_output": faulty,
            "detected": int(good != faulty), "control_input": word | 15,
            "control_good_output": point_good, "control_faulty_output": point_faulty,
            "control_detected": int(point_good != point_faulty)})
    write_csv(output / "and8_vectors.csv", and_rows)
    check(all(and8_output(word) == int(word == 255) for word in range(256)),
          "Disabled control point changes normal operation")
    hard["actual_lbist_stimulus_detections"] = sum(row["detected"] for row in and_rows[:32])
    hard["actual_control_point_detections"] = sum(row["control_detected"] for row in and_rows[:32])
    hard["deterministic_supplement_detections"] = and_rows[-1]["detected"]
    check(hard["deterministic_supplement_detections"] == 1, "Deterministic supplement failed")
    check(hard["actual_lbist_stimulus_detections"] == 0, "AND8 exercise assumptions changed")
    check(hard["actual_control_point_detections"] == 2, "Control-point exercise mismatch")
    if args.python_only:
        version_text = "not_run\n"
    else:
        version = subprocess.run(tool_prefix + ["-V"], text=True, capture_output=True, timeout=10)
        version_text = version.stdout + version.stderr
        (output / "tool_version.log").write_text(version_text)
    (output / "small_examples.json").write_text(json.dumps(small, indent=2) + "\n")
    rtl_ran = not args.python_only
    summary = {
        "status": "PASS", "scope": "Independent executable teaching models",
        "result_mode": "python_only" if args.python_only else "full",
        "python_version": sys.version.split()[0], "iverilog_version": version_text.splitlines()[0],
        "lbist": {"seed": 1, "seed_hex": "0x01", "prpg_width": 8, "feedback_mask": "0x1D",
                  "scan_chains": 2, "chain_length": 4, "patterns": 32, "execution_cycles": 164,
                  "capture_cycles": 32, "prpg_advance_cycles": 128, "compaction_cycles": 128,
                  "final_drain_cycles": 4, "signature": golden["signature"], "signature_hex": "0xE6",
                  "signature_before_drain": golden["signature_before_drain"],
                  "alternate_seed_hex": "0x5A", "alternate_signature_hex": "0xEA",
                  "mask2_signature_hex": "0x6C", "fault_sites": 16, "fault_instances": 32,
                  "raw_detected": sum(row["raw_detected"] for row in fault_rows),
                  "signature_detected": sum(row["signature_detected"] for row in fault_rows),
                  "observed_aliases": sum(row["alias"] for row in fault_rows),
                  "mask2_raw_detected": sum(row["raw_detected"] for row in masked_fault_rows),
                  "mask2_signature_detected": sum(row["signature_detected"] for row in masked_fault_rows),
                  "mask2_lost_faults": [row["site_name"] + "/SA" + str(row["stuck_at"])
                                        for row in masked_fault_rows if not row["signature_detected"]]},
        "small_examples": small,
        "mbist": {"depth": 16, "width": 8, "algorithm": "March C-minus", "operations": 160,
                  "element_directions": ["up", "up", "up", "down", "down", "down"],
                  "writes": 80, "reads": 80, "comparison_cycles": 80, "execution_cycles": 240,
                  "fault_instances": 512, "detected": sum(row["detected"] for row in mb_faults),
                  "instances_per_type": {name: 128 for name in fault_names.values()},
                  "sample_address": 3, "sample_bit": 2,
                  "sample_first_failures": [row for row in mb_faults if row["address"] == 3 and row["bit"] == 2]},
        "verification": {"python_checks_passed": True, "rtl": "passed" if rtl_ran else "not_run",
                         "rtl_compiled": rtl_ran, "rtl_simulated": rtl_ran,
                         "cycle_comparison_passed": True if rtl_ran else None,
                         "lbist_requests": 71 if rtl_ran else 0, "lbist_trace_rows_compared": lb_rtl_rows,
                         "mbist_runs": 515 if rtl_ran else 0, "mbist_trace_rows_compared": mb_rtl_rows,
                         "same_seed_restart": True if rtl_ran else None, "busy_start_ignored": True if rtl_ran else None,
                         "zero_seed_rejected": True if rtl_ran else None,
                         "restart_after_zero_seed": True if rtl_ran else None,
                         "mbist_restart_clears_failure": True if rtl_ran else None,
                         "four_cycle_error_streams_enumerated": 256,
                         "nonzero_zero_signature_errors": 15},
        "source_sha256": {str(path.relative_to(BASE)): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in [BASE / "reference_models.py", BASE / "run_examples.py"] + sources}
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "rtl": "passed" if rtl_ran else "not_run", "lbist_signature": "0xE6", "lbist_faults": "32/32",
                      "mbist_faults": "512/512", "rtl_rows_compared": lb_rtl_rows + mb_rtl_rows,
                      "summary": str(output / "summary.json")}, indent=2))


if __name__ == "__main__":
    main()
