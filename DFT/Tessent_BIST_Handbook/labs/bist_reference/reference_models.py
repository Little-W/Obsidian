"""Standard-library reference models for cycle-accurate BIST lessons."""

from __future__ import annotations

import math
from itertools import product


def linear_step(state: int, width: int, taps: int) -> int:
    """Apply a left-shifting Galois linear transform."""
    return ((state << 1) & ((1 << width) - 1)) ^ (taps if state & (1 << (width - 1)) else 0)


def phase4(state: int) -> int:
    return ((state ^ (state >> 2)) & 1) | ((((state >> 1) ^ (state >> 3)) & 1) << 1)


def phase8(state: int) -> int:
    return ((state ^ (state >> 2) ^ (state >> 5)) & 1) | ((((state >> 1) ^ (state >> 3) ^ (state >> 7)) & 1) << 1)


def misr_step(state: int, response: tuple[int | None, int | None], width: int = 8,
              mask: int = 0) -> int:
    """Mask selected channels before injecting them into the linear transform."""
    clean = []
    for channel, value in enumerate(response):
        if mask & (1 << channel):
            clean.append(0)
        elif value in (0, 1):
            clean.append(value)
        else:
            raise ValueError("An unmasked unknown response cannot define a binary signature")
    taps, second_bit = (3, 2) if width == 4 else (0x1D, 4)
    return linear_step(state, width, taps) ^ clean[0] ^ (clean[1] << second_bit)


def ternary_xor(*values: int | None) -> int | None:
    """Propagate an unknown through a three-valued XOR operation."""
    return None if None in values else sum(values) & 1


def misr4_ternary_step(state: tuple[int | None, ...], response: tuple[int | None, int | None],
                       mask: int = 0) -> tuple[int | None, ...]:
    """Update a four-bit MISR whose state tuple is ordered from bit zero upward."""
    r0 = 0 if mask & 1 else response[0]
    r1 = 0 if mask & 2 else response[1]
    return (ternary_xor(state[3], r0), ternary_xor(state[0], state[3]),
            ternary_xor(state[1], r1), state[2])


def functional_capture(word: int, fault_site: int = -1, fault_value: int = 0) -> int:
    """Evaluate the eight-output CUT with one optional functional-net stuck-at fault."""
    x = [(word >> bit) & 1 for bit in range(8)]
    if 0 <= fault_site < 8:
        x[fault_site] = fault_value
    nodes = []
    for index in range(8):
        if index == 0:
            value = x[0] & x[1]
        elif index == 1:
            value = x[2] ^ x[3]
        elif index == 2:
            value = x[4] | x[5]
        elif index == 3:
            value = x[6] ^ x[7]
        elif index == 4:
            value = nodes[0] ^ nodes[2]
        elif index == 5:
            value = nodes[1] & nodes[3]
        elif index == 6:
            value = (x[0] & x[4]) | (x[3] & x[7])
        else:
            value = sum(x) & 1
        nodes.append(fault_value if fault_site == index + 8 else value)
    return sum(value << bit for bit, value in enumerate(nodes))


def and8_output(word: int, stuck_at_zero: bool = False, control_enable: bool = False) -> int:
    """Evaluate an AND8 with an optional four-input high control point."""
    effective = word | 15 if control_enable else word
    value = 1
    for bit in range(8):
        value &= (effective >> bit) & 1
    return 0 if stuck_at_zero else value


def lbist_run(seed: int = 1, patterns: int = 32, fault_site: int = -1,
              fault_value: int = 0, mask: int = 0) -> dict:
    """Execute scan loading, capture, overlapped unloading, and final draining."""
    if not 1 <= seed <= 255:
        raise ValueError("The PRPG seed must be a nonzero eight-bit value")
    if patterns < 1:
        raise ValueError("At least one capture is required")
    lfsr, chain, misr = seed, 0, 0
    rows, captures, stimuli, responses = [], [], [], []

    def tick(phase: int, pattern: int, shift: int, compact: bool) -> None:
        nonlocal lfsr, chain, misr
        raw = ((chain >> 3) & 1) | (((chain >> 7) & 1) << 1)
        inputs = phase8(lfsr) if phase == 1 else 0
        row = {"cycle": len(rows) + 1, "phase": phase, "pattern": pattern,
               "shift": shift, "lfsr_before": lfsr, "phase_bits": inputs,
               "chain_before": chain, "raw": raw, "compact_en": int(compact),
               "mask": mask, "misr_before": misr}
        if phase == 2:
            stimuli.append(chain)
            chain = functional_capture(chain, fault_site, fault_value)
            captures.append(chain)
        else:
            chain = ((((chain >> 4) << 1) | ((inputs >> 1) & 1)) & 15) << 4 | (((chain << 1) | (inputs & 1)) & 15)
            if compact:
                responses.append(raw)
                misr = misr_step(misr, (raw & 1, (raw >> 1) & 1), mask=mask)
            if phase == 1:
                lfsr = linear_step(lfsr, 8, 0x1D)
        row.update(lfsr_after=lfsr, chain_after=chain, misr_after=misr,
                   done=int(phase == 3 and shift == 3))
        rows.append(row)

    for pattern in range(patterns):
        for shift in range(4):
            tick(1, pattern, shift, pattern != 0)
        tick(2, pattern, 0, False)
    signature_before_drain = misr
    for shift in range(4):
        tick(3, patterns - 1, shift, True)
    return {"seed": seed, "patterns": patterns, "mask": mask, "signature": misr,
            "signature_before_drain": signature_before_drain, "cycles": rows,
            "stimuli": stimuli, "captures": captures, "responses": responses}


def march_operations(depth: int = 16) -> list[dict]:
    elements = [(False, ("w0",)), (False, ("r0", "w1")),
                (False, ("r1", "w0")), (True, ("r0", "w1")),
                (True, ("r1", "w0")), (True, ("r0",))]
    operations = []
    for element, (descending, ops) in enumerate(elements):
        addresses = range(depth - 1, -1, -1) if descending else range(depth)
        for address in addresses:
            for step, op in enumerate(ops):
                operations.append({"element": element, "step": step, "address": address,
                                   "is_read": int(op[0] == "r"), "data": 255 * int(op[1])})
    return operations


def mbist_run(fault_type: int = 0, fault_address: int = 0, fault_bit: int = 0) -> dict:
    """Model an issue edge followed by one check edge for every synchronous read."""
    memory = [0] * 16
    rows, failures = [], []
    fail_sty, op_count, compare_count, last_read = 0, 0, 0, 0
    operations = march_operations()
    for index, operation in enumerate(operations):
        address, data = operation["address"], operation["data"]
        bit_mask = 1 << fault_bit
        if operation["is_read"]:
            last_read = memory[address]
            if address == fault_address:
                if fault_type == 1:
                    last_read &= ~bit_mask
                elif fault_type == 2:
                    last_read |= bit_mask
            op_count += 1
            rows.append(dict(cycle=len(rows) + 1, action=1, **operation,
                             actual=last_read, compare=0, mismatch=0, fail_sty=fail_sty,
                             op_count=op_count, compare_count=compare_count, done=0))
            mismatch = int(last_read != data)
            compare_count += 1
            fail_sty |= mismatch
            row = dict(cycle=len(rows) + 1, action=2, **operation,
                       actual=last_read, compare=1, mismatch=mismatch, fail_sty=fail_sty,
                       op_count=op_count, compare_count=compare_count,
                       done=int(index == len(operations) - 1))
            rows.append(row)
            if mismatch:
                failures.append(row.copy())
        else:
            old = memory[address]
            new = data
            if address == fault_address:
                if fault_type == 1:
                    new &= ~bit_mask
                elif fault_type == 2:
                    new |= bit_mask
                elif fault_type == 3 and not (old & bit_mask) and (new & bit_mask):
                    new &= ~bit_mask
                elif fault_type == 4 and (old & bit_mask) and not (new & bit_mask):
                    new |= bit_mask
            memory[address] = new
            op_count += 1
            rows.append(dict(cycle=len(rows) + 1, action=0, **operation,
                             actual=last_read, compare=0, mismatch=0, fail_sty=fail_sty,
                             op_count=op_count, compare_count=compare_count, done=0))
    return {"cycles": rows, "failures": failures, "first_failure": failures[0] if failures else None,
            "fail_sty": fail_sty, "op_count": op_count, "compare_count": compare_count,
            "memory": memory}


def small_examples() -> dict:
    """Build the hand-calculation, masking, aliasing, and hard-node examples."""
    lfsr, rows = 1, []
    seen = set()
    while lfsr not in seen:
        seen.add(lfsr)
        phase = phase4(lfsr)
        next_lfsr = linear_step(lfsr, 4, 3)
        rows.append({"cycle": len(rows) + 1, "lfsr_before": lfsr,
                     "feedback": (lfsr >> 3) & 1, "phase_bits": phase,
                     "lfsr_after": next_lfsr})
        lfsr = next_lfsr
    assert len(rows) == 15 and lfsr == 1
    seen8, state8 = set(), 1
    while state8 not in seen8:
        seen8.add(state8)
        state8 = linear_step(state8, 8, 0x1D)
    assert len(seen8) == 255 and state8 == 1

    misr, misr_rows = 0, []
    for cycle, response in enumerate([(1, 0), (0, 1), (1, 1), (0, 0)], 1):
        after_linear = linear_step(misr, 4, 3)
        after = misr_step(misr, response, 4)
        misr_rows.append({"cycle": cycle, "misr_before": misr, "r0": response[0],
                          "r1": response[1], "after_linear": after_linear,
                          "injection": response[0] ^ (response[1] << 2), "misr_after": after})
        misr = after

    responses = [(0, 1), (None, 0), (1, None), (0, 1)]
    masks = [0, 1, 2, 0]
    masked, unmasked = [], []
    for fill in (0, 1):
        a, b = 0, 0
        for response, mask in zip(responses, masks):
            concrete = tuple(fill if value is None else value for value in response)
            a = misr_step(a, concrete, 4, mask)
            b = misr_step(b, concrete, 4)
        masked.append(a)
        unmasked.append(b)
    assert masked[0] == masked[1] and unmasked[0] != unmasked[1]
    show = lambda state: "".join("X" if bit is None else str(bit) for bit in reversed(state))
    ternary_normal = ternary_masked = (0, 0, 0, 0)
    x_rows = []
    for cycle, (response, mask) in enumerate(zip(responses, masks), 1):
        before = show(ternary_normal)
        ternary_normal = misr4_ternary_step(ternary_normal, response)
        ternary_masked = misr4_ternary_step(ternary_masked, response, mask)
        x_rows.append({"cycle": cycle, "r0": "X" if response[0] is None else response[0],
                       "r1": "X" if response[1] is None else response[1], "mask": mask,
                       "unmasked_before": before, "unmasked_after": show(ternary_normal),
                       "masked_after": show(ternary_masked)})
    concrete_signatures = []
    for assignment in product((0, 1), repeat=2):
        values = iter(assignment)
        normal, masked_result = 0, 0
        for response, mask in zip(responses, masks):
            concrete = tuple(next(values) if value is None else value for value in response)
            normal = misr_step(normal, concrete, 4)
            masked_result = misr_step(masked_result, concrete, 4, mask)
        concrete_signatures.append({"unknown_values": assignment, "unmasked": normal,
                                    "masked": masked_result})
        assert masked_result == 0
    assert show(ternary_normal) == "XX00" and show(ternary_masked) == "0000"
    try:
        misr_step(0, (None, 0), 4)
    except ValueError:
        unknown_rejected = True
    else:
        raise AssertionError("Unmasked X was accepted")

    alias_streams, histogram, error_rows = [], [0] * 16, []
    for sequence in range(256):
        signature = 0
        stream = [(sequence >> (2 * index)) & 3 for index in range(4)]
        for value in stream:
            signature = misr_step(signature, (value & 1, value >> 1), 4)
        histogram[signature] += 1
        error_rows.append({"error_id": sequence, "cycle1": stream[0], "cycle2": stream[1],
                           "cycle3": stream[2], "cycle4": stream[3], "signature": signature,
                           "nonzero": int(sequence != 0),
                           "nonzero_alias": int(sequence != 0 and signature == 0)})
        if signature == 0 and sequence != 0:
            alias_streams.append(stream)
    assert len(alias_streams) == 15 and histogram == [16] * 16
    alias = {"cycles": 4, "all_error_streams": 256, "nonzero_error_streams": 255,
             "nonzero_aliases": len(alias_streams), "fraction": "15/255",
             "all_stream_signature_histogram": histogram,
             "stream_a": [0, 0, 0, 0], "stream_b": alias_streams[0], "signature": 0}
    probability = lambda n, p: -math.expm1(n * math.log1p(-p))
    hard = {"independent_input_probability": 1 / 256, "patterns": 32,
            "detection_probability_32": probability(32, 1 / 256),
            "patterns_for_99_percent": math.ceil(math.log(0.01) / math.log1p(-1 / 256)),
            "four_inputs_forced_high_probability": 1 / 16,
            "test_point_detection_probability_32": probability(32, 1 / 16),
            "test_point_patterns_for_99_percent": math.ceil(math.log(0.01) / math.log1p(-1 / 16)),
            "deterministic_input": 255, "good_output": 1, "sa0_output": 0}
    return {"lfsr4_period": 15, "lfsr8_period": 255, "hand_cycles": rows, "misr4_cycles": misr_rows,
            "misr4_signature": misr, "misr4_error_dictionary": error_rows, "x_mask_cycles": x_rows,
            "x_mask": {"responses": responses, "masks": masks,
            "masked_fill_signatures": masked, "unmasked_fill_signatures": unmasked,
            "ternary_unmasked_final": show(ternary_normal), "ternary_masked_final": show(ternary_masked),
            "all_unknown_assignments": concrete_signatures,
            "unmasked_unknown_rejected": unknown_rejected}, "alias_example": alias,
            "and8": hard}
