#!/usr/bin/env python3
"""Executable teaching calculations for Chapters 09 through 12."""
from __future__ import annotations
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def scan_activity(initial, target):
    state = tuple(initial)
    rows = []
    for cycle, value in enumerate(reversed(target), 1):
        following = (value,) + state[:-1]
        transitions = sum(a != b for a, b in zip(state, following))
        rows.append({'cycle': cycle, 'input': value, 'before': ''.join(map(str,state)), 'after': ''.join(map(str,following)), 'transitions': transitions})
        state = following
    assert state == tuple(target)
    return sum(row['transitions'] for row in rows), rows

def minimum_fill(initial, cube):
    size = len(initial)
    serial_cube = list(reversed(cube))
    initial_cost = sum((size - 1 - i) * (initial[i] != initial[i + 1]) for i in range(size - 1))
    costs = {}
    for value in (0, 1):
        if serial_cube[0] in ('X', str(value)):
            costs[value] = (size * (value != initial[0]), [value])
    stages = [{str(k): v[0] for k, v in costs.items()}]
    for index in range(1, size):
        following = {}
        for value in (0, 1):
            if serial_cube[index] in ('X', str(value)):
                following[value] = min((cost + (size - index) * (previous != value), path + [value]) for previous, (cost, path) in costs.items())
        costs = following
        stages.append({str(k): v[0] for k, v in costs.items()})
    cost, path = min(costs.values())
    return initial_cost + cost, list(reversed(path)), stages

def entropy(probabilities):
    return -sum(p * math.log2(p) for p in probabilities if p)

def information_gain(dictionary, test_index, prior):
    groups = {}
    for fault, results in dictionary.items():
        groups.setdefault(results[test_index], []).append(fault)
    response_probabilities = [sum(prior[fault] for fault in group) for group in groups.values()]
    return entropy(response_probabilities), groups

def validate_fault_report(report):
    classes = ['detected', 'proven_untestable', 'aborted', 'undetected']
    assert all(isinstance(report[name], int) and report[name] >= 0 for name in classes)
    assert sum(report[name] for name in classes) == report['total']
    testable = report['total'] - report['proven_untestable']
    return {'fault_coverage_percent': 100 * report['detected'] / report['total'], 'test_coverage_percent': 100 * report['detected'] / testable}

def main():
    fills = {}
    for target in itertools.product((0,1), repeat=4):
        if target[0] == 1 and target[2] == 0:
            count, rows = scan_activity((0,1,1,0), target)
            fills[''.join(map(str,target))] = {'count': count, 'steps': rows}
    assert {k:v['count'] for k,v in fills.items()} == {'1000':5,'1001':12,'1100':6,'1101':13}
    best, target, stages = minimum_fill((0,1,1,0), '1X0X')
    assert best == 5 and target == [1,0,0,0]
    checked = 0
    for size in range(1,6):
        for initial in itertools.product((0,1), repeat=size):
            for cube in itertools.product('01X', repeat=size):
                expected = min(scan_activity(initial, candidate)[0] for candidate in itertools.product((0,1), repeat=size) if all(v == 'X' or int(v) == c for v,c in zip(cube,candidate)))
                actual, _, _ = minimum_fill(initial, cube)
                assert expected == actual
                checked += 1
    cores = {'A':(6,4,2), 'B':(4,3,2), 'C':(3,2,1)}
    schedules = []
    for starts in itertools.product(range(14), repeat=3):
        finish = max(starts[i]+cores[name][0] for i,name in enumerate(cores))
        if finish > 13: continue
        feasible = True
        for tick in range(finish):
            active = [name for i,name in enumerate(cores) if starts[i] <= tick < starts[i]+cores[name][0]]
            if sum(cores[name][1] for name in active)>6 or sum(cores[name][2] for name in active)>3:
                feasible=False
                break
        if feasible: schedules.append((finish, starts))
    schedule_optimum = min(schedules)
    assert schedule_optimum[0] == 10
    ramp_starts = (0,1)
    phase_power = [1,1,1,1,1,5]
    stagger_power = [sum(phase_power[t-s] for s in ramp_starts if 0 <= t-s < 6) for t in range(7)]
    assert stagger_power == [1,2,2,2,2,6,5]
    points={'A':(2,{1,2,3,4}),'B':(2,{3,4,5,6}),'C':(1,{5,7}),'D':(1,{6,8})}
    selected=[];covered=set();budget=4;greedy=[]
    while True:
        eligible=[name for name in points if name not in selected and points[name][0]<=budget]
        if not eligible: break
        best_name=min(eligible,key=lambda name:(-len(points[name][1]-covered)/points[name][0],name))
        gain=len(points[best_name][1]-covered)
        if not gain: break
        selected.append(best_name); covered|=points[best_name][1]; budget-=points[best_name][0]
        greedy.append({'selected':best_name,'newly_detectable':gain,'covered':sorted(covered),'remaining_budget':budget})
    assert selected == ['A','C','D'] and len(covered)==8
    functional_checks = 0
    for u,test_enable,control in itertools.product((0,1), repeat=3):
        force_one = u | (test_enable & control)
        force_zero = u & (1 - (test_enable & control))
        mux = ((1-test_enable) & u) | (test_enable & control)
        if not test_enable:
            assert force_one == force_zero == mux == u
            functional_checks += 3
        else:
            assert mux == control
            if control:
                assert force_one == 1 and force_zero == 0
    dictionary={'f1':['10','00','01'],'f2':['10','01','10'],'f3':['00','10','01'],'f4':['00','11','10']}
    uniform={name:.25 for name in dictionary}
    prior={'f1':.5,'f2':.25,'f3':.125,'f4':.125}
    diagnostic_results=[]
    for index in range(3):
        ig,groups=information_gain(dictionary,index,uniform)
        nonuniform_ig,_=information_gain(dictionary,index,prior)
        diagnostic_results.append({'test':f't{index+1}','information_bits':ig,'nonuniform_information_bits':nonuniform_ig,'groups':groups,'detected_faults':sum(values[index]!='00' for values in dictionary.values())})
    assert [x['information_bits'] for x in diagnostic_results]==[1,2,1]
    candidates=[f for f,rows in dictionary.items() if rows[0]=='10']
    assert candidates == ['f1','f2']
    candidates=[f for f in candidates if dictionary[f][2]=='10']
    assert candidates == ['f2']
    q=[1]*8;q[3]=0;scan_out=[]
    for _ in range(8):
        scan_out.append(q[-1]);q=[1]+q[:-1];q[3]=0
    assert scan_out == [1,1,1,1,0,0,0,0]
    responses={}
    for error in itertools.product((0,1),repeat=3):
        responses[''.join(map(str,error))] = ''.join(map(str,(error[0]^error[1], error[1]^error[2])))
    assert responses['111']=='00' and len({responses['100'],responses['010'],responses['001']})==3
    original={'total':10000,'detected':9650,'proven_untestable':100,'aborted':150,'undetected':100}
    revised={'total':10000,'detected':9770,'proven_untestable':100,'aborted':60,'undetected':70}
    reports={'initial':validate_fault_report(original),'current':validate_fault_report(revised)}
    shift_cycles=(50+1)*64
    duration_us=shift_cycles/50e6*1e6+50*8e-3+50*80e-3+10
    assert math.isclose(duration_us,79.68)
    exercise_results = {
        'activity_0000_to_1111': scan_activity((0,0,0,0),(1,1,1,1))[0],
        'bandwidth_two_schedule_duration': sum(value[0] for value in cores.values()),
        'online_test_occupancy_percent': (100+250+150)/100000*100,
        'four_candidates_split_3_1_bits': entropy([.75,.25]),
        'chain_position_from_sample_two': 8-1-2,
        'coverage_exercise': validate_fault_report({'total':2000,'detected':1900,'proven_untestable':20,'aborted':0,'undetected':80}),
        'forty_vector_execution_us': (40+1)*64/50e6*1e6 + 40*.008 + 40*.08 + 10,
    }
    assert exercise_results['activity_0000_to_1111'] == 4
    assert exercise_results['bandwidth_two_schedule_duration'] == 13
    assert math.isclose(exercise_results['online_test_occupancy_percent'], .5)
    assert exercise_results['chain_position_from_sample_two'] == 5
    assert math.isclose(exercise_results['forty_vector_execution_us'], 66)
    result={
      'scan_fill':fills,'dynamic_programming':{'minimum':best,'target':target,'stages':stages,'exhaustive_cases':checked},
      'power_example':{'dynamic_power_mW':.15*1000e-12*.8**2*50e6*1000,'resistive_droop_mV':.12*.35*1000,'inductive_droop_mV':40e-12*.5e9*1000},
      'schedule':{'optimal_duration':10,'example_starts':{'A':0,'B':6,'C':0},'sequential_duration':13,'stagger_power':stagger_power},
      'lbist':{'single_fault_probability':1/1024,'patterns_for_99_percent':math.ceil(math.log(.01)/math.log(1-1/1024))},
      'test_points':{'functional_checks':functional_checks,'greedy':greedy,'shift_cycles_before':101000,'shift_cycles_after':87720,'shift_reduction_percent':(101000-87720)/101000*100},
      'diagnosis':{'dictionary':dictionary,'tests':diagnostic_results,'prior_entropy':entropy(list(prior.values())),'scan_output':scan_out,'compactor':responses,'likelihood_ratio':19**3},
      'report_examples':reports,'execution_time':{'shift_cycles':shift_cycles,'total_us':duration_us},
      'exercises': exercise_results,
      'status':'passed'
    }
    output=ROOT/'checks/power_diagnosis_results.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'passed','dynamic_programming_cases':checked,'schedule_optimum':10,'lbist_patterns':result['lbist']['patterns_for_99_percent'],'output':str(output)},ensure_ascii=False))

if __name__=='__main__':
    main()
