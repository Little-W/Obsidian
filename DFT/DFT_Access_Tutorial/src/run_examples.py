"""Run digital protocol examples and export reproducible transaction tables."""
from pathlib import Path
import csv
import json
from protocol_models import (
    TAP, Jtag, SibNetwork, Wrapper, RawInstrument, BistInstrument,
    ToggleHandshake, bits_lsb, bits_msb, bits_value, shortest_tms_path,
    march_c_minus, logic_response, prpg_next, misr_next,
)

ROOT = Path(__file__).resolve().parents[1]
RESULTS = []


def check(name, condition, details=None):
    if not condition:
        raise AssertionError(name)
    RESULTS.append({"name": name, "passed": True, "details": details})


def reference_signature(fault=False):
    truth = []
    for number in range(16):
        a = number % 2
        b = (number // 2) % 2
        c = (number // 4) % 2
        d = number // 8
        truth.append((0 if fault else ((a * b + c) % 2))
                     + 2 * ((max(b, d) + a) % 2))
    p = [0, 0, 0, 1]
    m = [0, 0, 0, 0]
    records = []
    for step in range(12):
        seed = bits_value(p)
        response = truth[seed]
        new_m = m[1:] + [m[0] ^ m[1]]
        new_m[2] ^= (response >> 1) & 1
        new_m[3] ^= response & 1
        m = new_m
        p = p[1:] + [p[0] ^ p[1]]
        records.append({"step": step + 1, "prpg_before": seed,
                        "response": response, "misr_after": bits_value(m)})
    return bits_value(m), records


def test_tap():
    check("tap_has_16_states", len(TAP) == 16)
    for start in TAP:
        j = Jtag()
        j.state = start
        for _ in range(5):
            j.tick(1)
        check("five_high_tms_from_" + start, j.state == "Test-Logic-Reset")
    for target in TAP:
        path = shortest_tms_path("Test-Logic-Reset", target)
        state = "Test-Logic-Reset"
        for tms in path:
            state = TAP[state][tms]
        check("reachable_" + target, state == target, {"tms": path})
    j = Jtag()
    j.reset()
    output = j.load_instruction(10)
    check("ir_capture_low_bits_01", output[:2] == [1, 0])
    check("ir_load_10_cycles", len(j.trace[6:]) == 10 and j.instruction == 10)
    write_csv("tap_ir_1010.csv", j.trace[6:])
    j.load_instruction(j.IDCODE)
    output = j.scan("DR", [0] * 32)
    check("read_idcode", bits_value(list(reversed(output))) == 0x12345001)
    j.load_instruction(4)
    output = j.scan("DR", [1])
    check("unassigned_instruction_selects_bypass", output == [0])
    j.load_instruction(j.IJTAG_ACCESS)
    j.access_network(SM=1, SL=0)
    network = j.network
    network.instruments["M"].value = 0x5A
    for tms in [1, 0, 0]:
        j.tick(tms)
    stream = network.input_stream(M=0xA5)
    for bit in stream[:4]:
        j.tick(0, bit)
    j.tick(1, stream[4])
    j.tick(0)
    for _ in range(3):
        j.tick(0)
    check("pause_keeps_data_and_topology", network.instruments["M"].value == 0x5A
          and network.width == 10)
    j.tick(1)
    j.tick(0)
    for index, bit in enumerate(stream[5:]):
        j.tick(index == len(stream[5:]) - 1, bit)
    check("shift_keeps_update_storage", network.instruments["M"].value == 0x5A)
    j.tick(1)
    check("update_applies_payload", network.instruments["M"].value == 0xA5)
    j.tick(0)


def test_sib():
    topology_records = []
    for initial_m in [0, 1]:
        for initial_l in [0, 1]:
            for next_m in [0, 1]:
                for next_l in [0, 1]:
                    j = Jtag()
                    j.reset()
                    j.load_instruction(j.IJTAG_ACCESS)
                    j.access_network(SM=initial_m, SL=initial_l)
                    old_width = 2 + 8 * initial_m + 5 * initial_l
                    new_width = 2 + 8 * next_m + 5 * next_l
                    before = j.cycles
                    j.access_network(SM=next_m, SL=next_l, M=0xA5, L=0x13)
                    check(f"sib_{initial_m}{initial_l}_to_{next_m}{next_l}",
                          j.cycles - before == old_width + 5 and j.network.width == new_width)
                    topology_records.append({"before_SM": initial_m, "before_SL": initial_l,
                                             "after_SM": next_m, "after_SL": next_l,
                                             "shift_bits": old_width,
                                             "scan_cycles": old_width + 5,
                                             "next_length": new_width})
    write_csv("sib_all_topologies.csv", topology_records)
    for m in [0, 1, 0x80, 0xA5, 0xFF]:
        for l in [0, 1, 0x11, 0x1F]:
            j = Jtag()
            j.reset()
            j.load_instruction(j.IJTAG_ACCESS)
            j.access_network(SM=1, SL=1)
            j.access_network(M=m, L=l)
            result = j.access_network()
            check(f"serial_readback_M{m}_L{l}", result["M"] == m and result["L"] == l)
    j = Jtag()
    j.reset()
    j.load_instruction(j.IJTAG_ACCESS)
    check("open_M_stream", j.network.input_stream(SM=1, SL=0) == [0, 1])
    records = []
    for label, args in [("open_M", {"SM": 1, "SL": 0}),
                        ("write_M", {"M": 0xA5}),
                        ("read_M", {}), ("close_M", {"SM": 0})]:
        before, length = j.cycles, j.network.width
        stream = j.network.input_stream(**args)
        captured = j.access_network(**args)
        records.append({"operation": label, "old_length": length,
                        "tdi_time_order": "".join(map(str, stream)),
                        "captured": captured, "cycles": j.cycles - before,
                        "next_length": j.network.width})
    write_json("sib_example.json", records)
    write_csv("sib_example.csv", [{**r, "captured": json.dumps(r["captured"])} for r in records])


def test_chain_wrapper_and_board():
    check("chain_IR_pack", bits_value(list(reversed([1] * 5 + bits_lsb(10, 4)))) == 0x15F)
    check("chain_DR_pack", bits_value(list(reversed([0] + bits_lsb(0xA5, 8)))) == 0x14A)
    physical = [0] * 9
    for bit in [0] + bits_lsb(0xA5, 8):
        physical = [bit] + physical[:-1]
    check("chain_final_registers", bits_value(physical[:8]) == 0xA5 and physical[8] == 0)
    w = Wrapper()
    check("wrapper_reset_instruction", w.wir.value == w.WS_BYPASS)
    w.transfer(False, 1, 1)
    w.transfer(True, w.WS_EXTEST, 4)
    w.transfer(False, 0b1010, 4)
    check("wrapper_instruction_selects_wbr", w.wbr.value == 0b1010)
    w.transfer(True, w.WS_BYPASS, 4)
    w.transfer(False, 0, 1)
    check("wrapper_bypass_preserves_wbr", w.wbr.value == 0b1010 and w.wby.value == 0)
    driver = RawInstrument(1)
    board_records = []
    for pattern in [0, 1]:
        driver.update_value(pattern)
        for fault in [False, True]:
            received = 0 if fault else driver.value
            board_records.append({"drive": pattern, "stuck_at_0": fault,
                                  "capture": received, "mismatch": received != pattern})
    check("board_stuck_zero_detected_by_one", board_records[-1]["mismatch"])
    write_csv("boundary_scan_example.csv", board_records)


def test_bist():
    golden, golden_trace = reference_signature(False)
    faulty, faulty_trace = reference_signature(True)
    check("toy_lbist_fault_changes_signature", golden != faulty)
    check("march_operation_count", len(march_c_minus(8)) == 80)
    p, visited = 1, []
    for _ in range(15):
        visited.append(p)
        p = prpg_next(p)
    check("prpg_nonzero_cycle", p == 1 and len(set(visited)) == 15 and 0 not in visited)
    write_csv("lbist_good_trace.csv", golden_trace)
    write_csv("lbist_fault_trace.csv", faulty_trace)
    summary = []
    for kind in ["M", "L"]:
        for fault in [False, True]:
            m, l = BistInstrument("M", fault), BistInstrument("L", fault)
            l.expected = golden
            j = Jtag(SibNetwork(m, l))
            instrument = m if kind == "M" else l
            j.reset()
            j.load_instruction(j.IJTAG_ACCESS)
            j.access_network(SM=int(kind == "M"), SL=int(kind == "L"))
            initial_payload = instrument.capture_value()
            j.access_network(**{kind: initial_payload | 1})
            check(f"{kind}_{fault}_request_waits_for_test_clock", not instrument.busy)
            instrument.test_tick()
            check(f"{kind}_{fault}_request_acknowledged", instrument.busy and instrument.start_ack == 1)
            j.access_network(SM=0, SL=0)
            check(f"{kind}_{fault}_close_preserves_execution", instrument.busy and j.network.width == 2)
            instrument.run_cycles(80 if kind == "M" else 12)
            j.access_network(SM=int(kind == "M"), SL=int(kind == "L"))
            result = j.access_network()[kind]
            status = (result >> 32) & 0xFFFFFFFF
            check(f"{kind}_{fault}_completion_status", (status & 3) == 2 and bool(status & 4) == fault)
            instrument.run_cycles(20)
            check(f"{kind}_{fault}_unchanged_request_runs_once", instrument.run_count == 1)
            if kind == "L":
                check(f"{kind}_{fault}_signature_matches_reference",
                      instrument.observed == (faulty if fault else golden))
            elif fault:
                check("mbist_first_failure_address", instrument.fail_addr == 3)
            summary.append({"instrument": kind, "fault_injected": fault,
                            "test_cycles": 80 if kind == "M" else 12,
                            "status_hex": f"0x{status:08X}",
                            "signature": instrument.observed if kind == "L" else None,
                            "fail_address": instrument.fail_addr if kind == "M" and fault else None})
    instrument = BistInstrument("M")
    instrument.update_value(1)
    instrument.test_tick()
    instrument.run_cycles(3)
    instrument.update_value(5)
    instrument.test_tick()
    check("explicit_abort_stops_operation", instrument.aborted and not instrument.done and not instrument.busy)
    instrument = BistInstrument("L")
    instrument.expected = golden | 0x10
    instrument.update_value(instrument.capture_value() | 1)
    instrument.test_tick()
    instrument.seed = 7
    instrument.expected = 0
    instrument.run_cycles(12)
    check("lbist_latches_seed_and_low_four_expected_bits", instrument.done and not instrument.fail
          and instrument.observed == golden)
    write_json("bist_results.json", {"golden_signature": golden, "faulty_signature": faulty,
                                     "runs": summary})
    return golden, faulty


def test_handshake():
    for target_gap in [1, 2, 5, 11]:
        h = ToggleHandshake()
        h.send(0x31)
        for tick in range(80):
            h.source_tick()
            if tick % target_gap == 0:
                h.target_tick()
        check(f"handshake_target_gap_{target_gap}", h.accepted == 1 and h.received == 0x31
              and h.ack_sync[1] == h.request)
        h.send(0x72)
        for tick in range(80):
            h.source_tick()
            if tick % target_gap == 0:
                h.target_tick()
        check(f"handshake_second_transfer_{target_gap}", h.accepted == 2 and h.received == 0x72)


def access_cost():
    rows = [{"access_count": q, "fixed_13bit_cycles": 18*q,
             "select_M_cycles": 7 + 15*q, "both_open_cycles": 7 + 20*q}
            for q in range(1, 11)]
    check("cost_q3", rows[2]["fixed_13bit_cycles"] == 54 and rows[2]["select_M_cycles"] == 52)
    write_csv("access_cost.csv", rows)


def write_json(name, value):
    (ROOT / "examples" / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_csv(name, rows):
    with (ROOT / "examples" / name).open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    (ROOT / "examples").mkdir(exist_ok=True)
    (ROOT / "checks").mkdir(exist_ok=True)
    test_tap()
    test_sib()
    test_chain_wrapper_and_board()
    golden, faulty = test_bist()
    test_handshake()
    access_cost()
    output = {"model": "digital_protocol_teaching_model", "checks": len(RESULTS),
              "passed": len(RESULTS), "results": RESULTS}
    (ROOT / "checks" / "protocol_checks.json").write_text(json.dumps(output, indent=2) + "\n")
    print(f"Protocol checks: {len(RESULTS)}/{len(RESULTS)} passed")
    print(f"Toy LBIST signatures: good=0x{golden:X}, fault=0x{faulty:X}")
    print("Examples written to examples/")


if __name__ == "__main__":
    main()
