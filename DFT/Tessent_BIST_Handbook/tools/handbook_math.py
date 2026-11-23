#!/usr/bin/env python3
"""Check the numerical examples in the common and LBIST foundation chapters."""
from __future__ import annotations
from itertools import product
from pathlib import Path
import json
import math

ROOT=Path(__file__).resolve().parents[1]


def advance(s, width=4, feedback=3):
    return ((s<<1)&((1<<width)-1)) ^ (feedback if s&(1<<(width-1)) else 0)


def phase(s):
    return ((s>>0)^(s>>2))&1, ((s>>1)^(s>>3))&1


def compact(sequence, initial=0):
    state=initial
    for a,b in sequence:
        state=advance(state)^a^(b<<2)
    return state


def main():
    checks=[]
    def check(name,actual,expected):
        if isinstance(expected,float):
            assert math.isclose(actual,expected,rel_tol=1e-10,abs_tol=1e-12),(name,actual,expected)
        else:
            assert actual==expected,(name,actual,expected)
        checks.append(dict(name=name,actual=actual,expected=expected,status="PASS"))

    states=[];s=1
    for _ in range(15):states.append(s);s=advance(s)
    check("lfsr4_sequence",states,[1,2,4,8,3,6,12,11,5,10,7,14,15,13,9])
    check("lfsr4_return",s,1)
    check("zero_state",advance(0),0)
    check("phase_table",[phase(s) for s in states],[(1,0),(0,1),(1,0),(0,1),(1,1),(1,1),(1,1),(1,0),(0,0),(0,0),(0,1),(1,0),(0,0),(0,1),(1,1)])
    valid=[]
    for seed in range(1,16):
        first=phase(seed);second=phase(advance(seed))
        if first==(1,0) and second[1]==0:valid.append(seed)
    check("linear_seed_solutions",valid,[11,14])
    check("phase_identity",all(phase(advance(s))[0]==phase(s)[1] for s in range(16)),True)
    sequence=[(1,0),(0,1),(1,1),(0,0)]
    check("misr_zero_initial",compact(sequence),1)
    check("misr_initial_two",compact(sequence,2),7)
    check("concrete_alias",compact([(0,0),(1,0),(0,0),(0,1)]),0)
    signatures=[compact([(v&1,v>>1) for v in r]) for r in product(range(4),repeat=4)]
    check("zero_signatures",signatures.count(0),16)
    check("nonzero_aliases",signatures.count(0)-1,15)
    check("all_signature_counts",[signatures.count(i) for i in range(16)],[16]*16)
    check("conditional_alias_probability",15/255,1/17)
    chain=0;shifts=[]
    for b in [1,0,1,1]:chain=((chain<<1)&15)|b;shifts.append(chain)
    check("scan_shift_example",shifts,[1,2,5,11])
    def logic(v):
        x=[(v>>i)&1 for i in range(8)]
        n=[x[0]&x[1],x[2]^x[3],x[4]|x[5],x[6]^x[7]]
        n.extend([n[0]^n[2],n[1]&n[3],(x[0]&x[4])|(x[3]&x[7]),sum(x)%2])
        return sum(v<<i for i,v in enumerate(n))
    check("first_capture",logic(0x5A),0x3E)
    check("exercise_logic",logic(0xB3),0xCD)
    check("cycles_16_patterns",17*4+16,84)
    check("cycles_32_patterns",33*4+32,164)
    check("cycles_short_run",9*4+8,44)
    check("cycles_long_chain",33*8+32,296)
    check("different_frequencies",((10000+1)*1000+10000)/50e6+20000/200e6,0.20032)
    check("mbist_1024_one_cycle_us",10*1024/100e6*1e6,102.4)
    check("mbist_1024_read_wait_us",15*1024/100e6*1e6,153.6)
    check("mbist_exercise_operations",10*2048,20480)
    check("mbist_exercise_time_one_us",10*2048/80e6*1e6,256.0)
    check("mbist_exercise_time_wait_us",15*2048/80e6*1e6,384.0)
    check("scan_128_chains_shift",4097*500,2048500)
    check("scan_128_chains_capture",4096*2,8192)
    def count(p):return math.ceil(math.log(.01)/math.log(1-p))
    check("and8_patterns_99",count(1/256),1177)
    check("and4_control_patterns_99",count(1/16),72)
    check("and6_patterns_99",count(1/64),293)
    check("activity_reduction",1-14_000*1200/(10_000*2000),.16)
    check("integrated_test_time_us",max(120,180)+700+500+40,1420)
    check("weighted_specified_bits",6/(6+2),.75)
    check("coverage_all",910/1000*100,91.0)
    check("coverage_testable",910/950*100,95.78947368421052)
    result=dict(status="PASS",checks=checks,check_count=len(checks),and8_probabilities={str(p):1-(255/256)**p for p in [32,256,1024,1177]})
    destination=ROOT/"checks"/"handbook_math.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"PASS: {len(checks)} handbook calculations.")


if __name__=="__main__":main()
