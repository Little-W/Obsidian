#!/usr/bin/env python3
"""Enumerate teaching patterns, generate a compact set, and verify scan timing."""
import csv
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
SITES = ("n_and", "n_or", "n_xor", "n_sel")
FAULTS = tuple(itertools.product(SITES, (0, 1)))

def bit(x, n):
    return (x >> n) & 1

def capture(q, di, fault=None):
    a, b, c, d = (bit(q, i) for i in range(4))
    x, y = bit(di, 0), bit(di, 1)
    nodes = dict(n_and=a & x, n_or=c | y, n_xor=b ^ d, n_sel=y)
    if fault:
        nodes[fault[0]] = fault[1]
    values = (nodes["n_and"] ^ b, nodes["n_or"] & a,
              nodes["n_xor"] ^ x, c if nodes["n_sel"] else b)
    return sum(v << i for i, v in enumerate(values))

def shift(q, si):
    return ((q & 0b0101) << 1) | ((si & 2) << 1) | (si & 1)

def tail(q):
    return (bit(q, 3) << 1) | bit(q, 1)

def load(q):
    return ((bit(q, 3) << 1) | bit(q, 1), (bit(q, 2) << 1) | bit(q, 0))

def csv_file(name, items):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(items[0]))
        writer.writeheader()
        writer.writerows(items)

def main():
    OUT.mkdir(exist_ok=True)
    inputs = list(itertools.product(range(16), range(4)))
    detects = {
        pair: {f for f in FAULTS if capture(*pair) != capture(*pair, f)}
        for pair in inputs
    }
    # Verify that any starting state is flushed and both response bits per chain are recovered.
    checks = 0
    for old, target in itertools.product(range(16), repeat=2):
        high, low = load(target)
        observed_high = tail(old)
        mid = shift(old, high)
        observed_low = tail(mid)
        assert shift(mid, low) == target
        assert (observed_high, observed_low) == load(old)
        checks += 1
    missing, greedy = set(FAULTS), []
    while missing:
        p = max(inputs, key=lambda key: len(detects[key] & missing))
        assert detects[p] & missing
        greedy.append(p)
        missing -= detects[p]
    exact = []
    for n in range(1, len(greedy) + 1):
        exact = next((candidate for candidate in itertools.combinations(inputs, n)
                      if set.union(*(detects[p] for p in candidate)) == set(FAULTS)), [])
        if exact:
            break
    assert exact and len(exact) == 2 and not any(len(v) == 8 for v in detects.values())
    fmt = lambda f: f"{f[0]}/SA{f[1]}"
    csv_file("fault_dictionary.csv", [
        dict(state=f"{q:04b}", din=f"{di:02b}", good=f"{capture(q,di):04b}",
             **{fmt(f): f"{capture(q,di,f):04b}" for f in FAULTS},
             detected=" ".join(fmt(f) for f in FAULTS if f in detects[q,di]))
        for q,di in inputs
    ])
    trace, state, k = [], 0, 0
    for index, (q, di) in enumerate(list(exact) + [(0, 0)]):
        for label, si in zip(("shift_first", "shift_second"), load(q)):
            k += 1
            next_q = shift(state, si)
            trace.append(dict(cycle=k, pattern=index, phase=label, scan_en=1,
                              si=f"{si:02b}", din=f"{di:02b}", before=f"{state:04b}",
                              so_before=f"{tail(state):02b}", after=f"{next_q:04b}"))
            state = next_q
        if index < len(exact):
            k += 1
            next_q = capture(state, di)
            trace.append(dict(cycle=k, pattern=index, phase="capture", scan_en=0,
                              si="00", din=f"{di:02b}", before=f"{state:04b}",
                              so_before=f"{tail(state):02b}", after=f"{next_q:04b}"))
            state = next_q
    csv_file("cycle_trace.csv", trace)
    encode = lambda p: dict(state=f"{p[0]:04b}", din=f"{p[1]:02b}",
                             expected=f"{capture(*p):04b}",
                             detects=[fmt(f) for f in FAULTS if f in detects[p]])
    result = dict(status="PASS", candidates=len(inputs), fault_count=len(FAULTS),
                  detected=len(set.union(*detects.values())), shift_cases=checks,
                  exact=[encode(p) for p in exact], greedy=[encode(p) for p in greedy],
                  no_one_pattern_solution=True, cycles=len(trace))
    (OUT / "scan_model.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
