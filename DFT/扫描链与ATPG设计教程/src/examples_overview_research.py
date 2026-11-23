#!/usr/bin/env python3
"""Recompute the overview and research-analysis teaching examples."""
from pathlib import Path
from itertools import combinations
import json
import math

ROOT = Path(__file__).resolve().parents[1]

def close(actual, expected):
    if not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9):
        raise AssertionError((actual, expected))

def main():
    cases = []
    for a, b, c, d in [(1, 1, 0, 0), (1, 1, 0, 1)]:
        n1 = a & b
        n2 = n1 | c
        good = (n2 ^ d, n1 & d)
        faulty = (c ^ d, 0)
        assert good != faulty
        cases.append({'input': f'{a}{b}{c}{d}', 'good': list(good), 'faulty': list(faulty)})
    assert cases[0]['good'] == [1, 0] and cases[0]['faulty'] == [0, 0]
    assert cases[1]['good'] == [0, 1] and cases[1]['faulty'] == [1, 0]
    shift_hz = 20_000_000
    capture_hz = 100_000_000
    overlap_us = (4 * 4 / shift_hz + 3 / capture_hz) * 1e6
    four_chains_us = (4 * 2 / shift_hz + 3 / capture_hz) * 1e6
    separate_us = (3 * 2 * 4 / shift_hz + 3 / capture_hz) * 1e6
    close(overlap_us, 0.83)
    close(four_chains_us, 0.43)
    close(separate_us, 1.23)
    break_even_chips = 30 * 60 / 0.001
    close(break_even_chips, 1_800_000)
    small_coverage = {'initial_fault_percent': 8/10*100, 'initial_test_percent': 8/9*100,
                      'final_fault_percent': 9/10*100, 'final_test_percent': 9/9*100}
    close(small_coverage['initial_test_percent'], 88.8888888889)
    decisions = {'original_ms': 1000*20/1000, 'unbatched_ms': 600*(20+30)/1000,
                 'batched_ms': 600*(20+3)/1000}
    assert decisions == {'original_ms': 20.0, 'unbatched_ms': 30.0, 'batched_ms': 13.8}
    sets = {'L0': {'f0', 'f2'}, 'L1': {'f2'}, 'S0': {'f1', 'f2'}, 'S1': {'f2'}}
    universe = {'f0', 'f1', 'f2'}
    covers = []
    for size in range(1, len(sets)+1):
        covers = [list(c) for c in combinations(sets, size)
                  if set().union(*(sets[k] for k in c)) == universe]
        if covers:
            break
    assert covers == [['L0', 'S0']]
    deft = {'reference_patterns': 1786, 'assisted_patterns': 1298,
            'reduction_percent': (1786-1298)/1786*100,
            'reference_time_s': 1285.19, 'assisted_time_s': 3160.39,
            'time_ratio': 3160.39/1285.19}
    close(deft['reduction_percent'], 27.3236282195)
    close(deft['time_ratio'], 2.45908387165)
    pa, pb, eta = 0.4, 0.6, 0.25
    gradient = (1-pb, -pa)
    updated = (pa+eta*gradient[0], pb+eta*gradient[1])
    close(pa*(1-pb), 0.16)
    assert updated == (0.5, 0.5)
    close(updated[0]*(1-updated[1]), 0.25)
    fault_accounting = {'detected_initial': 920, 'reset_constraints': 40,
                        'blocked': 30, 'resource_limited': 10, 'total': 1000}
    assert sum(v for k,v in fault_accounting.items() if k != 'total') == fault_accounting['total']
    fault_accounting['after_reset_fix_percent'] = (920+40)/1000*100
    fault_accounting['after_excluding_reset_percent'] = 920/(1000-40)*100
    close(fault_accounting['after_reset_fix_percent'], 96)
    close(fault_accounting['after_excluding_reset_percent'], 95.8333333333)
    ablation = {'combined_reduction_percent': (1000-850)/1000*100,
                'second_step_reduction_percent': (900-850)/900*100}
    close(ablation['combined_reduction_percent'], 15)
    close(ablation['second_step_reduction_percent'], 5.55555555556)
    per_design = [(100-50)/100, (1000-900)/1000]
    aggregation = {'mean_reduction_percent': sum(per_design)/2*100,
                   'aggregate_reduction_percent': (1100-950)/1100*100}
    close(aggregation['mean_reduction_percent'], 30)
    close(aggregation['aggregate_reduction_percent'], 13.6363636364)
    screening = {'full_minutes': 20*30, 'filtered_minutes': 20*2+3*30}
    assert screening == {'full_minutes': 600, 'filtered_minutes': 130}
    result = {'overview_circuit': cases,
              'scan_time_us': {'overlap': overlap_us, 'four_chains': four_chains_us, 'separate': separate_us},
              'generation_cost_break_even_chips': break_even_chips, 'small_coverage': small_coverage,
              'decision_cost': decisions, 'mixed_loc_los_minimum_covers': covers,
              'deft_table_ii_arithmetic': deft,
              'probability_update': {'initial': [pa,pb], 'gradient': list(gradient), 'updated': list(updated),
                                     'initial_detection_probability': 0.16, 'updated_detection_probability': 0.25},
              'event_simulation_counts': {'dense': 1000*10000, 'active': 1000*500},
              'fault_accounting': fault_accounting, 'ablation': ablation,
              'aggregation_exercise': aggregation, 'screening_exercise': screening, 'passed': True}
    (ROOT/'checks/overview_research_results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
