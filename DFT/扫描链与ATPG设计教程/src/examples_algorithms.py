#!/usr/bin/env python3
"""Executable calculations for chapters 05, 06, and 07.

All circuits and numerical scenarios in this file are teaching examples.
Run with Python 3.10 or later; only the standard library is required.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from itertools import combinations, product
import json
from pathlib import Path

from teaching_examples import CIRCUIT, Circuit, Fault, Gate, covers, fault_miter, logic, solve

ROOT = Path(__file__).resolve().parents[1]


def bits(values):
    return "".join(str(v) for v in values)


def independent_good(x):
    a, b, c, d = x
    n1 = int(a == 1 and b == 1)
    n2 = int(n1 == 1 or c == 1)
    return (int(n2 != d), int(n1 == 1 and d == 1))


def detection_sets(circuit):
    patterns = list(product((0, 1), repeat=len(circuit.inputs)))
    return {
        fault.label(): {bits(p) for p in patterns
                        if circuit.simulate(p) != circuit.simulate(p, fault)}
        for fault in circuit.faults()
    }


def scoap(circuit):
    cc = {name: (1, 1) for name in circuit.inputs}
    for gate in circuit.gates:
        a, b = (cc[n] for n in gate.ins)
        if gate.op == "AND":
            cc[gate.out] = (1 + min(a[0], b[0]), 1 + a[1] + b[1])
        elif gate.op == "OR":
            cc[gate.out] = (1 + a[0] + b[0], 1 + min(a[1], b[1]))
        elif gate.op == "XOR":
            cc[gate.out] = (1 + min(a[0] + b[0], a[1] + b[1]),
                            1 + min(a[0] + b[1], a[1] + b[0]))
        else:
            raise ValueError(gate.op)
    co = {name: float("inf") for name in cc}
    for name in circuit.outputs:
        co[name] = 0
    branches = {}
    for gate in reversed(circuit.gates):
        for pin, name in enumerate(gate.ins):
            other = gate.ins[1 - pin]
            if gate.op == "AND":
                cost = cc[other][1]
            elif gate.op == "OR":
                cost = cc[other][0]
            else:
                cost = min(cc[other])
            value = 1 + co[gate.out] + cost
            branches[f"{gate.out}/pin{pin}"] = value
            co[name] = min(co[name], value)
    return {n: {"CC0": c[0], "CC1": c[1], "CO": co[n]} for n, c in cc.items()}, branches


def primitive_cnf(op):
    a, b, y = 1, 2, 3
    if op == "AND":
        return [(-a, -b, y), (a, -y), (b, -y)]
    if op == "OR":
        return [(a, b, -y), (-a, y), (-b, y)]
    if op == "XOR":
        return [(a, b, -y), (a, -b, y), (-a, b, y), (-a, -b, -y)]
    raise ValueError(op)


def greedy_cover(sets, universe):
    selected, covered, trace = [], set(), []
    while covered != universe:
        choice = max(sets, key=lambda name: (len(sets[name] - covered), name))
        new = sets[choice] - covered
        assert new
        selected.append(choice)
        covered |= sets[choice]
        trace.append({"selected": choice, "new": len(new), "cumulative": len(covered)})
    return selected, trace


def verified_completion(circuit, fault, partial, legal):
    """Find a complete legal detecting input for a small teaching cube."""
    if len(partial) != len(circuit.inputs) or any(v not in (0, 1, None) for v in partial):
        raise ValueError("Expected one binary value or None per input")
    unknown = [i for i, value in enumerate(partial) if value is None]
    legal_count = 0
    for values in product((0, 1), repeat=len(unknown)):
        candidate = list(partial)
        for index, value in zip(unknown, values):
            candidate[index] = value
        pattern = tuple(candidate)
        if not legal(pattern):
            continue
        legal_count += 1
        if circuit.simulate(pattern) != circuit.simulate(pattern, fault):
            return {"status": "SUCCESS", "pattern": pattern}
    return {"status": "NO_LEGAL_COMPLETION" if legal_count == 0 else "NO_DETECTING_COMPLETION"}


def finite_generation(circuit, required, legal, generator, max_attempt_rounds=2, max_calls=10):
    """Run a finite single-detection schedule with independently checked inputs.

    The supplied generator performs one bounded attempt and returns a status.
    The original required fault tuple is retained for final coverage reporting.
    """
    if max_attempt_rounds < 1 or max_calls < 0:
        raise ValueError("Invalid generation budget")
    required_faults = tuple(required)
    pending_faults = list(required_faults)
    results = {fault: "UNPROCESSED" for fault in required_faults}
    patterns, calls = [], []
    attempts = defaultdict(int)

    for _ in range(max_attempt_rounds):
        if not pending_faults or len(calls) >= max_calls:
            break
        retry_faults = []
        while pending_faults and len(calls) < max_calls:
            target = pending_faults.pop(0)
            if results[target] == "DETECTED":
                continue
            attempts[target] += 1
            result = generator(target, attempts[target])
            calls.append({"fault": target.label(), "attempt": attempts[target], "status": result["status"]})
            if result["status"] == "SUCCESS":
                pattern = tuple(result["pattern"])
                well_formed = len(pattern) == len(circuit.inputs) and all(v in (0, 1) for v in pattern)
                if not well_formed or not legal(pattern):
                    results[target] = "VALIDATION_ERROR"
                    continue
                detected = {fault for fault in required_faults
                            if circuit.simulate(pattern) != circuit.simulate(pattern, fault)}
                if target not in detected:
                    results[target] = "VALIDATION_ERROR"
                    continue
                patterns.append(pattern)
                for fault in detected:
                    results[fault] = "DETECTED"
                pending_faults = [fault for fault in pending_faults if fault not in detected]
                retry_faults = [fault for fault in retry_faults if fault not in detected]
            elif result["status"] == "PROVEN_UNTESTABLE":
                results[target] = "PROVEN_UNTESTABLE"
            elif result["status"] == "ABORT":
                results[target] = "RESOURCE_LIMIT"
                retry_faults.append(target)
            else:
                results[target] = "VALIDATION_ERROR"
        pending_faults = list(dict.fromkeys(pending_faults + retry_faults))

    for fault in pending_faults:
        if results[fault] == "UNPROCESSED":
            results[fault] = "RESOURCE_LIMIT"
    final_detected = {fault for fault in required_faults
                      if any(circuit.simulate(p) != circuit.simulate(p, fault) for p in patterns)}
    assert final_detected == {fault for fault, status in results.items() if status == "DETECTED"}
    return {
        "required_count": len(required_faults),
        "required_faults": [fault.label() for fault in required_faults],
        "patterns": [bits(pattern) for pattern in patterns],
        "results": {fault.label(): status for fault, status in results.items()},
        "calls": calls,
        "call_count": len(calls),
        "detected_count": len(final_detected),
        "all_fault_coverage_percent": 100 * len(final_detected) / len(required_faults) if required_faults else 100.0,
    }


def main():
    patterns = list(product((0, 1), repeat=4))
    faults = CIRCUIT.faults()
    assert len(faults) == 32
    assert all(CIRCUIT.simulate(p) == independent_good(p) for p in patterns)
    ds = detection_sets(CIRCUIT)
    target = Fault("stem", "n1", 0)
    assert ds[target.label()] == {"1100", "1101", "1111"}
    stem_example = (1, 1, 1, 1)
    assert CIRCUIT.simulate(stem_example) == (0, 1)
    assert CIRCUIT.simulate(stem_example, target) == (0, 0)
    assert CIRCUIT.simulate(stem_example, Fault("branch", "n2", 0, 0)) == (0, 1)

    and_circuit = Circuit(("a", "b"), (Gate("y", "AND", ("a", "b")),), ("y",))
    and_ds = detection_sets(and_circuit)
    assert and_ds["a/sa0"] == and_ds["b/sa0"] == and_ds["y/sa0"] == {"11"}
    assert and_ds["a/sa1"] == {"01"}
    assert and_ds["a/sa1"] < and_ds["y/sa1"] == {"00", "01", "10"}
    grouped = defaultdict(list)
    error_grouped = defaultdict(list)
    for fault in faults:
        grouped[tuple(sorted(ds[fault.label()]))].append(fault.label())
        signature = tuple(tuple(a ^ b for a, b in zip(CIRCUIT.simulate(p), CIRCUIT.simulate(p, fault)))
                          for p in patterns)
        error_grouped[signature].append(fault.label())
    assert len(grouped) == 16 and len(error_grouped) == 18

    conditional = []
    for a, b in product((0, 1), repeat=2):
        good = a & b
        faulty = 1 if (a == 0 and b == 1) else good
        conditional.append({"input": f"{a}{b}", "good": good, "output_sa1": 1,
                            "conditional_fault": faulty})
    assert [r["input"] for r in conditional if r["good"] != r["conditional_fault"]] == ["01"]
    data_budget = Decimal("1.00") - Decimal("0.08") - Decimal("0.07") - Decimal("0.05")
    assert data_budget == Decimal("0.80")
    assert Decimal("0.72") + Decimal("0.06") < data_budget
    assert Decimal("0.72") + Decimal("0.12") > data_budget
    assert Decimal("0.30") + Decimal("0.12") < data_budget
    assert round(100 * 9690 / 9800, 4) == 98.8776
    assert round(100 * 4800 / 4900, 4) == 97.9592

    sc, branches = scoap(CIRCUIT)
    expected_cc_co = {"a": (1, 1, 4), "b": (1, 1, 4), "c": (1, 1, 5), "d": (1, 1, 3),
                      "n1": (2, 3, 2), "n2": (4, 2, 2), "y": (4, 4, 0), "z": (2, 5, 0)}
    assert all((sc[n]["CC0"], sc[n]["CC1"], sc[n]["CO"]) == v for n, v in expected_cc_co.items())
    assert (1 + 5 + 4, 1 + min(2, 3)) == (10, 3)
    reconvergent = Circuit(("a", "b", "d"),
                          (Gate("n", "AND", ("a", "b")), Gate("r", "OR", ("n", "a")),
                           Gate("y", "XOR", ("r", "d")), Gate("z", "AND", ("n", "d"))), ("y", "z"))
    assert reconvergent.simulate((1, 1, 1)) == (0, 1)
    assert reconvergent.simulate((1, 1, 1), Fault("stem", "n", 0)) == (0, 0)

    primitive_checks = 0
    for op in ("AND", "OR", "XOR"):
        for a, b, y in product((0, 1), repeat=3):
            actual = solve(primitive_cnf(op), {1: bool(a), 2: bool(b), 3: bool(y)}) is not None
            assert actual == (logic(op, (a, b)) == y)
            primitive_checks += 1
    not_checks = 0
    for a, y in product((0, 1), repeat=2):
        assert (solve([(1, 2), (-1, -2)], {1: bool(a), 2: bool(y)}) is not None) == (y == 1-a)
        not_checks += 1
    branching_formula = [(1, 2), (-1, 2), (1, -2)]
    branching_witnesses = [bits(x) for x in product((0, 1), repeat=2)
                           if solve(branching_formula, {1: bool(x[0]), 2: bool(x[1])}) is not None]
    assert branching_witnesses == ["11"]
    assert solve(branching_formula, {1: False}) is None
    assert solve(primitive_cnf("AND"), {1: False, 3: True}) is None
    miter_checks = 0
    for fault in faults:
        cnf, inputs = fault_miter(CIRCUIT, fault)
        for pattern in patterns:
            exists = solve(cnf.clauses, dict(zip(inputs, map(bool, pattern)))) is not None
            assert exists == (bits(pattern) in ds[fault.label()])
            miter_checks += 1

    redundant = Circuit(("a", "b"), (Gate("n", "AND", ("a", "b")),
                                      Gate("y", "OR", ("a", "n"))), ("y",))
    redundant_ds = detection_sets(redundant)
    assert not redundant_ds["n/sa0"]
    assert redundant_ds["n/sa1"] == {"00", "01"}

    legal_d_zero = lambda pattern: pattern[3] == 0
    illegal_detecting_pattern = (1, 1, 0, 1)
    assert CIRCUIT.simulate(illegal_detecting_pattern) != CIRCUIT.simulate(illegal_detecting_pattern, target)
    illegal_completion = verified_completion(CIRCUIT, target, illegal_detecting_pattern, legal_d_zero)
    assert illegal_completion["status"] == "NO_LEGAL_COMPLETION"
    legal_completion = verified_completion(CIRCUIT, target, (1, 1, 0, None), legal_d_zero)
    assert legal_completion == {"status": "SUCCESS", "pattern": (1, 1, 0, 0)}
    constrained_cube_checks = 0
    for partial in product((0, 1, None), repeat=4):
        result = verified_completion(CIRCUIT, target, partial, legal_d_zero)
        has_witness = all(value is None or value == expected
                          for value, expected in zip(partial, (1, 1, 0, 0)))
        assert (result["status"] == "SUCCESS") == has_witness
        if result["status"] == "SUCCESS":
            assert result["pattern"] == (1, 1, 0, 0)
        constrained_cube_checks += 1

    def bounded_teaching_generator(fault, attempt):
        candidate_budget = 0 if fault.site == "a" else 1
        if candidate_budget == 0:
            return {"status": "ABORT"}
        cnf, inputs = fault_miter(redundant, fault)
        assignment = solve(cnf.clauses)
        if assignment is None:
            return {"status": "PROVEN_UNTESTABLE"}
        return {"status": "SUCCESS", "pattern": tuple(int(assignment.get(v, False)) for v in inputs)}

    mixed_targets = (Fault("stem", "n", 0), Fault("stem", "a", 0), Fault("stem", "n", 1))
    mixed_generation = finite_generation(redundant, mixed_targets, lambda p: True, bounded_teaching_generator)
    assert mixed_generation["call_count"] == 4
    assert mixed_generation["required_count"] == 3 and mixed_generation["detected_count"] == 1
    assert mixed_generation["results"] == {
        "n/sa0": "PROVEN_UNTESTABLE", "a/sa0": "RESOURCE_LIMIT", "n/sa1": "DETECTED"}
    assert sum(call["fault"] == "n/sa0" for call in mixed_generation["calls"]) == 1
    assert sum(call["fault"] == "a/sa0" for call in mixed_generation["calls"]) == 2
    limited_generation = finite_generation(redundant, mixed_targets, lambda p: True,
                                           bounded_teaching_generator, max_calls=2)
    assert limited_generation["call_count"] == 2 and limited_generation["required_count"] == 3
    assert limited_generation["results"]["n/sa1"] == "RESOURCE_LIMIT"
    empty_budget_generation = finite_generation(redundant, mixed_targets, lambda p: True,
                                                bounded_teaching_generator, max_calls=0)
    assert empty_budget_generation["call_count"] == 0
    assert set(empty_budget_generation["results"].values()) == {"RESOURCE_LIMIT"}
    illegal_generation = finite_generation(
        CIRCUIT, (target,), legal_d_zero,
        lambda fault, attempt: {"status": "SUCCESS", "pattern": illegal_detecting_pattern})
    assert illegal_generation["call_count"] == 1 and illegal_generation["detected_count"] == 0
    assert illegal_generation["patterns"] == []
    assert illegal_generation["results"][target.label()] == "VALIDATION_ERROR"
    nondetecting_generation = finite_generation(
        CIRCUIT, (target,), legal_d_zero,
        lambda fault, attempt: {"status": "SUCCESS", "pattern": (0, 0, 0, 0)})
    assert nondetecting_generation["detected_count"] == 0
    assert nondetecting_generation["results"][target.label()] == "VALIDATION_ERROR"

    sequences = {}
    for cycles in (1, 2):
        detecting = []
        for xs in product((0, 1), repeat=cycles):
            r, q = 0, 0
            rf, qf = 0, 0
            for x in xs:
                r, q = x, r
                rf, qf = 0, rf
            if q != qf:
                detecting.append(bits(xs))
        sequences[str(cycles)] = detecting
    assert sequences == {"1": [], "2": ["10", "11"]}

    matrix = covers(CIRCUIT)
    assert matrix["minimum_count"] == 4
    disjoint_targets = ["a/sa1", "b/sa1", "z/sa0", "z/pin1/sa1"]
    assert all(ds[a].isdisjoint(ds[b]) for a, b in combinations(disjoint_targets, 2))
    all_faults = set(ds)
    rowsets = {row["pattern"]: set(row["detects"]) for row in matrix["matrix"]}
    covered = set()
    actual_greedy_trace = []
    for pattern in matrix["greedy_patterns"]:
        new = rowsets[pattern] - covered
        covered |= rowsets[pattern]
        actual_greedy_trace.append({"pattern": pattern, "new": len(new), "cumulative": len(covered)})
    assert covered == all_faults
    retained = ["1101", "0100", "1011", "1100", "0000", "1111"]
    deletion = []
    for pattern in list(reversed(retained)):
        rest = [p for p in retained if p != pattern]
        union = set().union(*(rowsets[p] for p in rest))
        removable = union == all_faults
        if removable:
            retained.remove(pattern)
        deletion.append({"pattern": pattern, "removed": removable, "remaining": len(retained)})
    assert retained == ["1101", "0100", "1011", "1100"]

    counter_sets = {"A": {1, 2, 3, 4}, "B": {1, 2, 5}, "C": {3, 4, 6}}
    counter_greedy, counter_trace = greedy_cover(counter_sets, set(range(1, 7)))
    assert len(counter_greedy) == 3 and counter_sets["B"] | counter_sets["C"] == set(range(1, 7))
    deletion_sets = {"A": {1, 2}, "B": {3, 4}, "C": {5, 6}, "D": {1, 3, 5}, "E": {2, 4, 6}}
    deletion_retained = list(deletion_sets)
    for name in list(reversed(deletion_retained)):
        other = [n for n in deletion_retained if n != name]
        if set().union(*(deletion_sets[n] for n in other)) == set(range(1, 7)):
            deletion_retained.remove(name)
    assert deletion_retained == ["A", "B", "C"]
    assert deletion_sets["D"] | deletion_sets["E"] == set(range(1, 7))
    cube_a_value, cube_a_mask = 0b1100, 0b1110
    cube_b_value, cube_b_mask = 0b0001, 0b0001
    assert ((cube_a_value ^ cube_b_value) & cube_a_mask & cube_b_mask) == 0
    assert ((cube_a_value & cube_a_mask) | (cube_b_value & cube_b_mask)) == 0b1101
    assert cube_a_mask | cube_b_mask == 0b1111
    assert {"1100", "1101"} <= ds["n1/sa0"]
    assert "1110" not in ds["n1/sa0"]
    assert {bits(p) for p in patterns if p[3] == 1} <= ds["d/sa0"]

    parallel = []
    for a, b in [(1, 0), (1, 1)]:
        input_a = (15 if a else 0) & ~(1 << 1)
        input_b = (15 if b else 0) | (1 << 2)
        output = (input_a & input_b) | (1 << 3)
        good = a & b
        error = output ^ (15 if good else 0)
        expected = [good, 0 & b, a & 1, 1]
        assert [(output >> lane) & 1 for lane in range(4)] == expected
        parallel.append({"input": f"{a}{b}", "A_word": f"{input_a:04b}", "B_word": f"{input_b:04b}",
                         "output_word": f"{output:04b}", "error_word": f"{error:04b}"})

    deductive = []
    for a, b in product((0, 1), repeat=2):
        la = {f"a/sa{1-a}"}
        lb = {f"b/sa{1-b}"}
        if a == 1 and b == 1:
            output_list = la | lb
        elif a == 0 and b == 0:
            output_list = la & lb
        elif a == 0:
            output_list = la - lb
        else:
            output_list = lb - la
        output_list |= {f"y/sa{1-(a&b)}"}
        stem_detected = {f.label() for f in and_circuit.faults(False)
                         if and_circuit.simulate((a,b)) != and_circuit.simulate((a,b), f)}
        assert output_list == stem_detected
        deductive.append({"input": f"{a}{b}", "detected": sorted(output_list)})

    report = {
        "scope": "Synthetic Boolean, fixed-delay-budget, and set-cover teaching calculations.",
        "coverage": {"all_percent": 100 * 9600 / 10000,
                     "testable_percent": 100 * 9600 / (10000-200),
                     "weighted_collapsed_percent": 100 * (5+2) / (5+3+2)},
        "timing_ns": {"period": 1.0, "tcq": 0.08, "setup": 0.07, "uncertainty": 0.05,
                      "data_budget": 0.8, "healthy_slow_path": 0.72, "defective_slow_path": 0.84,
                      "healthy_fast_path": 0.30, "defective_fast_path": 0.42},
        "target_detection_sets": {k: sorted(v) for k,v in ds.items()},
        "and_detection_sets": {k: sorted(v) for k,v in and_ds.items()},
        "conditional_fault": conditional,
        "detection_equivalence_classes": len(grouped),
        "error_response_equivalence_classes": len(error_grouped),
        "scoap": sc, "branch_observability": branches,
        "gate_cnf_truth_checks": primitive_checks,
        "not_cnf_truth_checks": not_checks,
        "dpll_branching_witnesses": branching_witnesses,
        "fixed_input_miter_checks": miter_checks,
        "redundant_node_faults": {"sa0": sorted(redundant_ds["n/sa0"]), "sa1": sorted(redundant_ds["n/sa1"])},
        "generation_control": {
            "constrained_cube_checks": constrained_cube_checks,
            "illegal_detecting_pattern": bits(illegal_detecting_pattern),
            "illegal_completion_status": illegal_completion["status"],
            "verified_legal_completion": bits(legal_completion["pattern"]),
            "mixed_outcomes": mixed_generation,
            "total_call_budget": limited_generation,
            "zero_call_budget": empty_budget_generation,
            "illegal_candidate": illegal_generation,
            "nondetecting_candidate": nondetecting_generation,
        },
        "two_register_sequence_witnesses": sequences,
        "minimum_pattern_count": matrix["minimum_count"], "minimum_patterns": matrix["minimum_patterns"],
        "pairwise_disjoint_faults": disjoint_targets,
        "greedy_trace": actual_greedy_trace,
        "reverse_delete_trace": deletion,
        "pattern_counts": [{"pattern": r["pattern"], "outputs": r["outputs"], "detected": len(r["detects"])}
                           for r in matrix["matrix"]],
        "set_cover_counterexample": {"greedy": counter_greedy, "trace": counter_trace, "optimum": ["B", "C"]},
        "reverse_deletion_counterexample": {"retained": deletion_retained, "optimum": ["D", "E"]},
        "parallel_fault_words": parallel, "deductive_fault_lists": deductive,
        "status": "passed"
    }
    (ROOT / "checks").mkdir(exist_ok=True)
    output = ROOT / "checks" / "algorithms_results.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "cnf_truth_checks": primitive_checks,
                      "fixed_input_miter_checks": miter_checks, "minimum_patterns": matrix["minimum_patterns"],
                      "output": str(output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
