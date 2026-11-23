"""Recompute the handbook's explicit arithmetic examples; no Tessent model is used."""
from __future__ import annotations
from pathlib import Path
import json, math

ROOT=Path(__file__).resolve().parents[1]

def detection_probability(q: float, patterns: int) -> float:
    return -math.expm1(patterns * math.log1p(-q))

def execution_cycles(patterns: int, shift: int, capture: int, pauses: int) -> int:
    return patterns * (shift + capture + pauses) + shift

def main():
    cycles=execution_cycles(256,128,8,16)
    assert cycles==39040
    execution_us=cycles*20/1000
    total_us=execution_us+150+30
    assert abs(total_us-960.8)<1e-9
    n_max=math.floor(((1000-180)*1000/20-128)/152)
    assert n_max==268
    domains={"12_4":[math.ceil(1500/12),math.ceil(452/4)],
             "11_5":[math.ceil(1500/11),math.ceil(452/5)]}
    assert domains=={"12_4":[125,113],"11_5":[137,91]}
    result={
        "scope":"Original textbook arithmetic; not commercial-tool results",
        "chain_capacity":{"functional":1920,"additional_test_point_flops":32,
                          "chains":16,"ideal_max_length":math.ceil(1952/16),
                          "mean_capacity_remaining":128-1952/16,
                          "domain_allocations":domains},
        "controller_configuration":{"mask_bits_for_16_chains_ratio4":16//4,
                                    "ncp_patterns_75_25":[256*75//100,256*25//100],
                                    "capture_window_ns":8*20,
                                    "window_remaining_after_sync_and_pulses_ns":8*20-40-20},
        "random_detection":{"q_2pow_minus20_patterns65536":detection_probability(2**-20,65536),
                            "q_2pow_minus10_patterns4096":detection_probability(2**-10,4096)},
        "coverage_example":{"all_ratio":18800/22000,"relevant_ratio":18800/20000,
                            "candidate_ratios":[17200/20000,18400/20000,18800/20000,19200/20000]},
        "timing_example":{"controller_cycles":cycles,"execution_us":execution_us,
                          "configuration_us":150,"isolation_and_restore_us":30,
                          "total_us":total_us,"maximum_patterns_in_1ms":n_max,
                          "additional_32_warmup_us":32*152*20/1000,
                          "total_us_with_50ns_tck":execution_us+75+30},
        "setup_hold_example":{"setup_margin_ps":10000-(80+9750+70+80),
                              "setup_margin_after_35ps_extra_delay":10000-(80+9750+35+70+80),
                              "test_point_margin_ps":80-35,
                              "test_point_and_route_margin_ps":80-35-50,
                              "hold_margin_ps":40+30-(80+20)},
        "power_example_mw":{"alpha_0_5":0.5*2e-9*0.8**2*50e6*1000,
                            "alpha_0_15":0.15*2e-9*0.8**2*50e6*1000},
    }
    target=ROOT/'results/engineering_examples.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
