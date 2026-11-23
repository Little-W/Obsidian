#!/usr/bin/env python3
"""Execute the scan, clock, and TAP calculations in chapters 01 to 04.

Uses Python 3.10+ and the standard library. The state models describe the
explicit teaching examples; electrical timing values are arithmetic inputs.
"""
from __future__ import annotations

from decimal import Decimal
from itertools import combinations, permutations, product
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def scan_shift(state, incoming):
    """List order is nearest SI first; SO is sampled before the active edge."""
    current = list(state)
    outgoing = []
    trace = []
    for bit in incoming:
        outgoing.append(current[-1])
        current = [bit] + current[:-1]
        trace.append(list(current))
    return current, outgoing, trace


def next_state(q, a):
    return [q[0] ^ q[1], q[2] & a, q[1] | q[3], q[0] & (1 - q[2])]


def allocations(total, groups):
    if groups == 1:
        if total >= 1:
            yield (total,)
        return
    for n in range(1, total - groups + 2):
        for rest in allocations(total - n, groups - 1):
            yield (n,) + rest


def balance_groups(sizes, chains):
    candidates = []
    for counts in allocations(chains, len(sizes)):
        longest = max((size + count - 1) // count for size, count in zip(sizes, counts))
        candidates.append((longest, counts))
    return min(candidates), candidates


def is_acyclic(nodes, edges, removed=()):
    remaining = set(nodes) - set(removed)
    indegree = {node: 0 for node in remaining}
    adj = {node: [] for node in remaining}
    for source, dest in edges:
        if source in remaining and dest in remaining:
            indegree[dest] += 1
            adj[source].append(dest)
    ready = [n for n, degree in indegree.items() if degree == 0]
    seen = 0
    while ready:
        node = ready.pop()
        seen += 1
        for dest in adj[node]:
            indegree[dest] -= 1
            if indegree[dest] == 0:
                ready.append(dest)
    return seen == len(remaining)


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def path_length(order, positions):
    return sum(distance(positions[a], positions[b]) for a, b in zip(order, order[1:]))


TAP = {
    'Test-Logic-Reset': ('Run-Test/Idle', 'Test-Logic-Reset'),
    'Run-Test/Idle': ('Run-Test/Idle', 'Select-DR-Scan'),
    'Select-DR-Scan': ('Capture-DR', 'Select-IR-Scan'),
    'Capture-DR': ('Shift-DR', 'Exit1-DR'),
    'Shift-DR': ('Shift-DR', 'Exit1-DR'),
    'Exit1-DR': ('Pause-DR', 'Update-DR'),
    'Pause-DR': ('Pause-DR', 'Exit2-DR'),
    'Exit2-DR': ('Shift-DR', 'Update-DR'),
    'Update-DR': ('Run-Test/Idle', 'Select-DR-Scan'),
    'Select-IR-Scan': ('Capture-IR', 'Test-Logic-Reset'),
    'Capture-IR': ('Shift-IR', 'Exit1-IR'),
    'Shift-IR': ('Shift-IR', 'Exit1-IR'),
    'Exit1-IR': ('Pause-IR', 'Update-IR'),
    'Pause-IR': ('Pause-IR', 'Exit2-IR'),
    'Exit2-IR': ('Shift-IR', 'Update-IR'),
    'Update-IR': ('Run-Test/Idle', 'Select-DR-Scan'),
}


def tap_states(tms, start='Run-Test/Idle'):
    state = start
    trace = []
    for bit in tms:
        before = state
        state = TAP[state][bit]
        trace.append({'before': before, 'tms': bit, 'after': state})
    return state, trace


def transaction_tms(kind, width):
    if kind not in ('IR', 'DR') or width < 1:
        raise ValueError('kind and positive register width required')
    entry = [1, 1, 0, 0] if kind == 'IR' else [1, 0, 0]
    return entry + [0] * (width - 1) + [1, 1, 0]


def apply_register_transaction(kind, width, value, captured=0):
    """Logical register bit zero is nearest TDO; active shift edges are explicit."""
    tms = transaction_tms(kind, width)
    _, trace = tap_states(tms)
    bits = [(value >> i) & 1 for i in range(width)]
    register = None
    bit_index = 0
    outgoing = []
    for event in trace:
        if event['before'] == 'Capture-' + kind:
            register = captured
        if event['before'] == 'Shift-' + kind:
            outgoing.append(register & 1)
            register = (register >> 1) | (bits[bit_index] << (width - 1))
            bit_index += 1
            event['tdi'] = bits[bit_index - 1]
    if bit_index != width:
        raise AssertionError('unexpected shift edge count')
    return register, outgoing, trace


def decimal(*values):
    return [Decimal(str(value)) for value in values]


def main():
    checks = []

    def check(name, actual, expected):
        if actual != expected:
            raise AssertionError(f'{name}: actual={actual!r}, expected={expected!r}')
        checks.append({'name': name, 'result': 'passed', 'value': actual})

    loaded, old_output, load_trace = scan_shift([0, 1, 1, 0], [1, 0, 1, 1])
    check('four_stage_load', loaded, [1, 1, 0, 1])
    check('old_state_unload', old_output, [0, 1, 1, 0])
    check('four_stage_load_trace', load_trace,
          [[1, 0, 1, 1], [0, 1, 0, 1], [1, 0, 1, 0], [1, 1, 0, 1]])
    captured = next_state(loaded, 1)
    check('functional_capture', captured, [0, 0, 1, 1])
    fault_capture = list(captured)
    fault_capture[1] = 1
    later, good_out, overlap_trace = scan_shift(captured, [0, 1, 0, 1])
    _, bad_out, _ = scan_shift(fault_capture, [0, 1, 0, 1])
    check('overlap_next_state', later, [1, 0, 1, 0])
    check('good_response', good_out, [1, 1, 0, 0])
    check('faulty_response', bad_out, [1, 1, 1, 0])
    check('failure_cycle', [i + 1 for i, (a, b) in enumerate(zip(good_out, bad_out)) if a != b], [3])
    _, marker, _ = scan_shift([0] * 4, [1, 0, 0, 0, 0])
    check('single_marker_output', marker, [0, 0, 0, 0, 1])
    small, _, _ = scan_shift([0, 0, 0], [0, 0, 1, 0, 1])
    check('short_chain_last_positions', small, [1, 0, 1])
    exhaustively_loaded = 0
    for length in range(1, 7):
        for initial in product((0, 1), repeat=length):
            for target in product((0, 1), repeat=length):
                final, out, _ = scan_shift(initial, reversed(target))
                if final != list(target) or out != list(reversed(initial)):
                    raise AssertionError('exhaustive serial transfer mismatch')
                exhaustively_loaded += 1
    check('exhaustive_scan_cases', exhaustively_loaded, 5460)
    shift_cycles = (1000 + 1) * 200
    total_time = Decimal(shift_cycles) / Decimal(20_000_000)
    total_time += Decimal(1000) * (Decimal('4e-9') + Decimal('100e-9')) + Decimal('10e-6')
    check('shift_cycles', shift_cycles, 200200)
    check('total_test_time_ms', float(total_time * 1000), 10.124)
    check('unbalanced_chain_factor', 350 / 200, 1.75)
    check('chapter1_time_exercise_ms', float(Decimal(201 * 500) / Decimal(25_000_000) * 1000), 4.02)

    best, candidates = balance_groups([500, 400, 300], 6)
    check('six_chains_optimum', [best[0], list(best[1])], [250, [2, 2, 2]])
    seven, _ = balance_groups([500, 400, 300], 7)
    check('seven_chains_optimum', [seven[0], list(seven[1])], [200, [3, 2, 2]])
    five, _ = balance_groups([700, 500], 5)
    check('five_chains_exercise', [five[0], list(five[1])], [250, [3, 2]])
    coords = {'A': (0, 0), 'B': (10, 0), 'C': (20, 0),
              'D': (0, 10), 'E': (10, 10), 'F': (20, 10)}
    check('initial_scan_wire_length', path_length('AFBDCE', coords), 120)
    check('reordered_scan_wire_length', path_length('ABCFED', coords), 50)
    min_length = min(path_length(order, coords) for order in permutations(coords))
    check('exact_minimum_over_720_orders', min_length, 50)
    nodes = ('r0', 'r1', 'r2', 'r3')
    edges = (('r0', 'r1'), ('r1', 'r2'), ('r2', 'r0'), ('r2', 'r3'), ('r3', 'r2'))
    single = [list(c) for c in combinations(nodes, 1) if is_acyclic(nodes, edges, c)]
    check('single_scan_feedback_removal', single, [['r2']])
    excluded_r2 = [list(c) for c in combinations(('r0', 'r1', 'r3'), 2) if is_acyclic(nodes, edges, c)]
    check('partial_scan_exercise', excluded_r2, [['r0', 'r3'], ['r1', 'r3']])
    logical = {'A': 1, 'B': 0, 'C': 1, 'D': 0}
    check('original_scan_stream', [logical[n] for n in reversed('ABCD')], [0, 1, 0, 1])
    check('reordered_scan_stream', [logical[n] for n in reversed('ACBD')], [0, 0, 1, 1])
    permitted = [(s0, s1) for s0, s1 in product((0, 1), repeat=2) if s0 == 0 and s1 == 1]
    forbidden = [(s0, s1) for s0, s1 in product((0, 1), repeat=2) if s0 == 0 and s0 == 1]
    check('independent_compression_positions', permitted, [(0, 1)])
    check('conflicting_compression_positions', forbidden, [])
    check('full_scan_shift_cycles', (1000 + 1) * 200, 200200)
    check('partial_scan_shift_cycles', (4000 + 1) * 60, 240060)
    check('chapter2_pattern_tradeoff', (1400 + 1) * 160, 224160)

    def loc_next(q, a=1, b=1):
        return [a, q[0] & b]

    q1 = loc_next([0, 0])
    q2 = loc_next(q1)
    check('loc_states', [q1, q2], [[1, 0], [1, 1]])
    los, _, _ = scan_shift([0, 0], [1])
    check('los_launch_state', los, [1, 0])
    check('los_capture_state', loc_next(los), [1, 1])
    period, skew, cq, logic_delay, setup, uncertainty = decimal(2, .05, .12, 1.70, .10, .08)
    setup_slack = period + skew - cq - logic_delay - setup - uncertainty
    check('setup_slack_ns', float(setup_slack), .05)
    check('setup_slack_with_defect_ns', float(setup_slack - Decimal('.20')), -.15)
    cq, path, skew, hold, uncertainty = decimal(.04, .02, .12, .03, .01)
    hold_slack = cq + path - skew - hold - uncertainty
    check('hold_slack_ns', float(hold_slack), -.10)
    check('hold_slack_with_delay_ns', float(hold_slack + Decimal('.13')), .03)
    check('los_latest_enable_change_ns', float(Decimal('102') - Decimal('.1') - Decimal('.6')), 101.3)
    check('reset_recovery_slack_ns', float(Decimal('2') - Decimal('1.2') - Decimal('.3')), .5)
    check('reset_removal_slack_ns', float(Decimal('1.2') - Decimal('.15')), 1.05)
    check('late_reset_recovery_slack_ns', float(Decimal('2') - Decimal('1.85') - Decimal('.3')), -.15)
    check('chapter3_setup_exercise_ns', float(Decimal('1.5') - Decimal('.03') - Decimal('.1') - Decimal('1.1') - Decimal('.12') - Decimal('.08')), .07)
    check('chapter3_enable_exercise_ns', float(Decimal('12') - Decimal('.15') - Decimal('.8')), 11.05)

    for state in TAP:
        final, _ = tap_states([1] * 5, start=state)
        if final != 'Test-Logic-Reset':
            raise AssertionError(f'reset from {state} failed')
    check('tap_reset_initial_states', len(TAP), 16)
    ir, ir_out, ir_trace = apply_register_transaction('IR', 4, 0b0010)
    check('ir_loaded', ir, 2)
    check('ir_cycles', len(ir_trace), 10)
    check('ir_tms_sequence', [r['tms'] for r in ir_trace], [1, 1, 0, 0, 0, 0, 0, 1, 1, 0])
    dr, dr_out, dr_trace = apply_register_transaction('DR', 8, 0xA5, captured=0x96)
    check('dr_loaded', dr, 0xA5)
    check('dr_cycles', len(dr_trace), 13)
    check('dr_response_bits', dr_out, [0, 1, 1, 0, 1, 0, 0, 1])
    for kind in ('IR', 'DR'):
        for width in range(1, 13):
            for value in {0, 1, (1 << width) - 1, (1 << width) // 3}:
                loaded, out, trace = apply_register_transaction(kind, width, value, captured=value)
                if loaded != value or len(trace) != width + (6 if kind == 'IR' else 5):
                    raise AssertionError('TAP width sweep failed')
                if out != [(value >> i) & 1 for i in range(width)]:
                    raise AssertionError('TAP captured response failed')
    check('tap_register_widths_checked', list(range(1, 13)), list(range(1, 13)))
    check('reset_ir_dr_cycles', 6 + len(ir_trace) + len(dr_trace), 29)
    check('two_tap_ir_dr_total', 6 + (5 + 4 + 6) + (32 + 1 + 5), 59)
    check('sib_single_access_cycles', (1 + 5) + (9 + 5), 20)
    check('sib_repeated_open_cycles', 10 * ((1 + 5) + (9 + 5)), 200)
    check('sib_persistent_open_cycles', (1 + 5) + 10 * (9 + 5), 146)
    sib_stream = [1] + [(0x96 >> i) & 1 for i in range(8)]
    sib_loaded, _, _ = scan_shift([0] * 9, sib_stream)
    check('sib_transmitted_bits', sib_stream, [1, 0, 1, 1, 0, 1, 0, 0, 1])
    check('sib_control_after_loading', sib_loaded[-1], 1)
    instrument = sum(sib_loaded[7 - i] << i for i in range(8))
    check('sib_instrument_after_loading', instrument, 0x96)
    check('serial_transfer_s', 10**9 / 20_000_000, 50.0)
    check('parallel_transfer_s', 10**9 / (8 * 50_000_000), 2.5)
    check('effective_parallel_transfer_s', 10**9 / (8 * 50_000_000 * .8), 3.125)
    check('two_core_fixed_bandwidth_s', max(800 / 50, 200 / 50), 16.0)
    check('two_core_reassigned_bandwidth_s', 200 / 50 + 600 / 100, 10.0)
    check('chapter4_ir_dr_exercise', (5 + 6) + (17 + 5), 33)
    check('chapter4_three_tap_exercise', (4 + 5 + 6 + 6) + (64 + 1 + 1 + 5), 92)
    check('chapter4_sib_exercise', (1 + 5) + (17 + 5), 28)

    report = {
        'date': '2026-11-19',
        'chapters': ['01', '02', '03', '04'],
        'result': 'passed',
        'named_checks': len(checks),
        'checks': checks,
        'scan_load_trace': load_trace,
        'scan_overlap_trace': overlap_trace,
        'chain_allocation_candidates': [{'longest': n, 'chains_per_group': c} for n, c in candidates],
        'ir_transaction': ir_trace,
        'dr_transaction': dr_trace,
        'scope': 'Deterministic teaching models and arithmetic; electrical timing inputs are illustrative.',
    }
    out = ROOT / 'checks' / 'hardware_results.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'result': 'passed', 'named_checks': len(checks),
                      'exhaustive_scan_cases': exhaustively_loaded,
                      'scan_order_candidates': 720,
                      'tap_reset_states': len(TAP), 'output': str(out)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
