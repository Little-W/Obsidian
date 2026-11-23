#!/usr/bin/env python3
"""Compute and check the numerical examples in MBIST chapters 01 through 10."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json
from math import hypot, isclose, log2, ceil
from pathlib import Path

from march_reference import trace

ROOT = Path(__file__).resolve().parents[1]


def repair_options(defects, rows, columns, spare_rows, spare_columns):
    """Enumerate whole-row/whole-column repair selections for a small array."""
    if rows <= 0 or columns <= 0 or spare_rows < 0 or spare_columns < 0:
        raise ValueError("array dimensions must be positive; spare counts nonnegative")
    points = set(defects)
    if any(not (0 <= r < rows and 0 <= c < columns) for r, c in points):
        raise ValueError("defect coordinate outside array")
    choices = []
    for nr in range(min(rows, spare_rows) + 1):
        for row_set in combinations(range(rows), nr):
            for nc in range(min(columns, spare_columns) + 1):
                for column_set in combinations(range(columns), nc):
                    if all(r in row_set or c in column_set for r, c in points):
                        choices.append({"rows": list(row_set), "columns": list(column_set)})
    return choices


def schedule_intervals(jobs, fixed_power_mw, budget_mw):
    """Check half-open execution intervals with one active job per controller."""
    events = sorted({t for j in jobs for t in (j["start_us"], j["end_us"])})
    result = []
    if any(j["end_us"] <= j["start_us"] or j["power_mw"] <= 0 for j in jobs):
        raise ValueError("jobs need positive duration and power")
    for start, end in zip(events, events[1:]):
        active = [j for j in jobs if j["start_us"] <= start < j["end_us"]]
        controllers = [j["controller"] for j in active]
        if len(set(controllers)) != len(controllers):
            raise ValueError("two steps overlap on one controller")
        power = fixed_power_mw + sum(j["power_mw"] for j in active)
        if power > budget_mw:
            raise ValueError("schedule exceeds chip power budget")
        result.append({"start_us": start, "end_us": end,
                       "active": [j["name"] for j in active], "power_mw": power})
    return result


def compute():
    results = {}
    checked = 0

    def equal(value, expected):
        nonlocal checked
        if isinstance(expected, (int, float)):
            if not isclose(value, expected, rel_tol=1e-12, abs_tol=1e-12):
                raise AssertionError(f"calculation {value!r} differs from {expected!r}")
        elif value != expected:
            raise AssertionError(f"calculation {value!r} differs from {expected!r}")
        checked += 1

    cycles = 10 * 1024 + 32 + 4
    access_us = (256 + 64 + 32) / 20
    runtime_us = cycles / 100
    results["01_runtime"] = {"cycles": cycles, "run_us": runtime_us,
                             "access_us": access_us, "total_us": runtime_us + access_us}
    equal(runtime_us + access_us, 120.36)
    a1 = 2800 + 8 * 350 + 500 + 900
    a2 = 2 * 2800 + 8 * 350 + 500 + 500
    results["01_area"] = {"one_controller_um2": a1, "two_controllers_um2": a2,
                          "saving_percent": (a2 - a1) / a2 * 100}
    equal(a1, 7000)
    equal(a2, 9400)
    results["01_exercise"] = {"run_us": 10 * 256 / 80, "load_us": 480 / 10}
    equal(results["01_exercise"], {"run_us": 32.0, "load_us": 48.0})

    address, columns = 726, 8
    row, column = divmod(address, columns)
    results["02_address"] = {"word_address_bits": ceil(log2(1024)),
                             "row": row, "column": column, "recombined": row * columns + column}
    equal((row, column), (90, 6))
    equal(row * columns + column, address)
    old, data, byte_enable = 0xA55A33CC, 0x12345678, 0b0101
    mask = sum(0xFF << (8 * b) for b in range(4) if (byte_enable >> b) & 1)
    updated = (old & (~mask & 0xFFFFFFFF)) | (data & mask)
    results["02_byte_mask"] = {"old": hex(old), "data": hex(data),
                               "mask": hex(mask), "result": hex(updated)}
    equal(updated, 0xA5343378)
    results["02_capacity"] = {"words": 2048, "word_bits": 64,
                              "address_bits": ceil(log2(2048)), "capacity_bits": 2048 * 64,
                              "capacity_kib": 2048 * 64 / 8 / 1024, "march_accesses": 2048 * 10}
    equal(results["02_capacity"]["capacity_kib"], 16)

    accesses = trace(16, 8)
    read_indices = [i for i, a in enumerate(accesses) if a.address == 8 and a.op == "r"]
    phases = dict(Counter(a.phase for a in accesses))
    results["04_march"] = {"accesses": len(accesses), "phase_accesses": phases,
                           "address8_read_indices": read_indices,
                           "fault_instances": 16 * 8 * 4}
    equal(len(accesses), 160)
    equal(read_indices, [32, 64, 94, 126, 151])
    equal(phases, {"UP_INIT": 16, "UP_FLIP": 32, "UP_RESTORE": 32,
                   "DOWN_FLIP": 32, "DOWN_RESTORE": 32, "DOWN_VERIFY": 16})
    a32 = trace(32, 16)
    equal(a32[116].address, 10)
    equal(a32[116].phase, "UP_RESTORE")
    equal(a32[116].op, "r")

    program_bits = 12 * 40 + 64
    load_us = (program_bits + 48) / 20
    run_us = (160 + 16) / 100
    results["05_soft_program"] = {"program_bits": program_bits, "load_us": load_us,
                                  "run_us": run_us, "once_us": load_us + run_us,
                                  "load_share_percent": load_us / (load_us + run_us) * 100,
                                  "100_runs_one_load_us": load_us + 100 * run_us,
                                  "100_runs_each_load_us": 100 * (load_us + run_us)}
    equal(load_us + run_us, 31.36)
    equal(load_us + 100 * run_us, 205.6)
    equal(100 * (load_us + run_us), 3136)
    retention = 256 / 50 + 500 + 256 / 50
    results["05_retention"] = {"one_background_us": retention, "two_backgrounds_us": 2 * retention}
    equal(retention, 510.24)
    equal(2 * retention, 1020.48)
    results["05_exercise"] = {"load_us": 800 / 25, "run_us": 10240 / 200,
                              "total_us": 800 / 25 + 10240 / 200}
    equal(results["05_exercise"]["total_us"], 83.2)

    power_mw = 0.08 * 200
    current_ma = 60 / 0.8
    results["06_power"] = {"macro_mw": power_mw, "three_macros_mw": 3 * power_mw,
                           "current_ma": current_ma, "drop_mv": current_ma * 0.25}
    equal(power_mw, 16)
    equal(current_ma * 0.25, 18.75)
    jobs = [dict(name="A", controller="C1", start_us=0, end_us=100, power_mw=60),
            dict(name="B", controller="C1", start_us=100, end_us=180, power_mw=30),
            dict(name="C", controller="C2", start_us=100, end_us=220, power_mw=50)]
    intervals = schedule_intervals(jobs, 12, 112)
    equal([x["power_mw"] for x in intervals], [72, 92, 62])
    equal(jobs[1]["start_us"] >= jobs[0]["end_us"], True)
    makespan = max(j["end_us"] for j in jobs)
    results["06_schedule"] = {"jobs": jobs, "intervals": intervals, "makespan_us": makespan,
                              "serial_us": 300, "reduction_percent": (300 - makespan) / 300 * 100,
                              "disjoint_A_C_lower_bound_us": 100 + 120}
    equal(makespan, 100 + 120)
    results["06_access_bandwidth"] = {"one_load_us": 2048 / 20, "three_loads_us": 3 * 2048 / 20}
    equal(results["06_access_bandwidth"]["three_loads_us"], 307.2)
    results["06_geometry"] = {"design_diagonal_um": hypot(3000, 4000),
                              "limit_um": 0.15 * hypot(3000, 4000),
                              "cluster_diagonal_um": hypot(600, 450), "hpwl_um": 600 + 450}
    equal(hypot(600, 450), 750)
    results["06_dimensions"] = {"shared_positions": 128 * 16,
                                "shared_us": 10 * 128 * 16 / 100,
                                "separate_us": 10 * (128 * 4 + 32 * 16) / 100}
    equal(results["06_dimensions"]["shared_us"], 204.8)
    equal(results["06_dimensions"]["separate_us"], 102.4)

    results["07_comparison"] = {"time_reduction_percent": (300 - 200) / 300 * 100,
                                "hpwl_increase_percent": (90 - 50) / 50 * 100,
                                "minimum_steps_from_power": ceil(120 / 60)}
    equal(results["07_comparison"]["hpwl_increase_percent"], 80)
    equal(results["07_comparison"]["minimum_steps_from_power"], 2)

    results["08_ijtag"] = {"path_bits": 2 + 32 + 16, "access_us": (2 * 50 + 16) / 20,
                           "one_scan_us": 50 / 20}
    equal(results["08_ijtag"]["access_us"], 5.8)
    defects = {(1, 2), (1, 5), (6, 5)}
    options = repair_options(defects, 8, 8, 1, 1)
    extra_options = repair_options(defects | {(4, 7)}, 8, 8, 1, 1)
    results["08_repair"] = {"defects": sorted(defects), "solutions": options,
                            "solutions_after_added_defect": extra_options,
                            "exercise_solutions": repair_options({(2, 1), (2, 4), (5, 4)}, 8, 8, 1, 1)}
    equal(options, [{"rows": [1], "columns": [5]}])
    equal(extra_options, [])
    equal(results["08_repair"]["exercise_solutions"], [{"rows": [2], "columns": [4]}])
    repair_bits = 2 * (1 + ceil(log2(8)))
    results["08_repair_load"] = {"bits_per_macro": repair_bits, "four_macros_bits": 4 * repair_bits,
                                 "fetch_us": 3 / 10, "shift_us": 32 / 20,
                                 "total_us": 3 / 10 + 32 / 20}
    equal(repair_bits, 8)
    equal(results["08_repair_load"]["total_us"], 1.9)
    capacity_bytes = 64 * 1024
    nwords = capacity_bytes // 4
    copy_us = capacity_bytes / 8 / 200
    march_us = 10 * nwords / 200
    results["08_system_test"] = {"words": nwords, "march_us": march_us,
                                 "one_copy_us": copy_us, "both_copies_us": 2 * copy_us,
                                 "service_us": march_us + 2 * copy_us + 10}
    equal(results["08_system_test"]["service_us"], 911.12)

    path_ns = 0.18 + 1.15 + 2.05
    budget250 = 4 - 0.15 - 0.20
    budget333 = 3 - 0.15 - 0.20
    stages = [0.18 + 1.15, 0.18 + 2.05]
    results["09_setup"] = {"path_ns": path_ns, "budget_250mhz_ns": budget250,
                            "slack_250mhz_ns": budget250 - path_ns,
                            "slack_333mhz_ns": budget333 - path_ns,
                            "pipeline_delays_ns": stages,
                            "pipeline_slacks_ns": [budget333 - d for d in stages],
                            "minimum_period_ns": path_ns + 0.35,
                            "maximum_frequency_mhz": 1000 / (path_ns + 0.35)}
    equal(budget250 - path_ns, 0.27)
    equal(budget333 - path_ns, -0.73)
    equal(budget333 - stages[0], 1.32)
    equal(budget333 - stages[1], 0.42)
    results["09_hold_and_pipeline"] = {"hold_before_ns": 0.07 - 0.12,
                                       "hold_after_ns": 0.07 + 0.08 - 0.12,
                                       "cycles_latency2": 256 + 2, "cycles_latency3": 256 + 3}
    equal(results["09_hold_and_pipeline"]["hold_after_ns"], 0.03)
    before = 4 * 1800 + 8 * 400 + 900
    after = 2 * 1800 + 8 * 400 + 1800 + 600
    results["09_area_speed"] = {"before_um2": before, "after_um2": after,
                                 "saving_percent": (before - after) / before * 100,
                                 "before_us": 10000 / 250, "after_us": 10000 / 200}
    equal(before, 11300)
    equal(after, 9200)
    results["10_timeout"] = {"timeout_us": (10 * 1024 / 100 + 16) * 1.5}
    equal(results["10_timeout"]["timeout_us"], 177.6)
    results["10_repeated_runs"] = {"old_once_us": 10 + 200, "new_once_us": 80 + 160,
                                   "old_ten_us": 10 + 10 * 200, "new_ten_us": 80 + 10 * 160}
    equal(results["10_repeated_runs"], {"old_once_us": 210, "new_once_us": 240,
                                        "old_ten_us": 2010, "new_ten_us": 1680})
    return {"passed": True, "models": len(results), "numeric_checks": checked,
            "scope": "Explicit teaching models for arithmetic, scheduling, repair and timing",
            "tessent_execution": "not_run", "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "checks/handbook_calculations.json")
    args = parser.parse_args()
    result = compute()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("passed", "models", "numeric_checks", "tessent_execution")}, indent=2))


if __name__ == "__main__":
    main()
