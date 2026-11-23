#!/usr/bin/env python3
"""Executable arithmetic and algorithms for chapter 08; Python standard library."""
from __future__ import annotations
from itertools import product
from pathlib import Path
import json
import random

ROOT = Path(__file__).resolve().parents[1]


def xor_sum(values):
    value = 0
    for item in values:
        value ^= item
    return value


def binary_vector(values, name):
    try:
        vector = list(values)
    except TypeError as exc:
        raise ValueError(f'{name} must be a sequence of binary integers.') from exc
    if any(not isinstance(value, int) or value not in (0, 1) for value in vector):
        raise ValueError(f'{name} must contain only binary integers.')
    return vector


def binary_matrix(matrix, ncols=None):
    try:
        rows = [binary_vector(row, 'Matrix row') for row in matrix]
    except TypeError as exc:
        raise ValueError('Matrix must be a sequence of rows.') from exc
    if ncols is None:
        ncols = len(rows[0]) if rows else 0
    if type(ncols) is not int or ncols < 0:
        raise ValueError('The matrix column count must be a nonnegative integer.')
    if any(len(row) != ncols for row in rows):
        raise ValueError('Every matrix row must have the specified column count.')
    return rows, ncols


def matvec(matrix, vector):
    vector = binary_vector(vector, 'Vector')
    rows, _ = binary_matrix(matrix, len(vector))
    return [xor_sum(a & b for a, b in zip(row, vector)) for row in rows]


def bits(vector):
    return ''.join(map(str, vector))


def gf2_solve(matrix, rhs, nvars=None):
    """Return a particular solution and a homogeneous basis.

    For an empty matrix, supply nvars to describe any remaining free variables.
    """
    coefficients, n = binary_matrix(matrix, nvars)
    rhs = binary_vector(rhs, 'Right-hand side')
    if len(coefficients) != len(rhs):
        raise ValueError('The right-hand side must have one value per matrix row.')
    rows = [row + [b] for row, b in zip(coefficients, rhs)]
    pivot_columns = []
    trace = []
    lead = 0
    for col in range(n):
        found = next((j for j in range(lead, len(rows)) if rows[j][col]), None)
        if found is None:
            continue
        rows[lead], rows[found] = rows[found], rows[lead]
        for j in range(len(rows)):
            if j != lead and rows[j][col]:
                rows[j] = [a ^ b for a, b in zip(rows[j], rows[lead])]
        pivot_columns.append(col)
        trace.append([r[:] for r in rows])
        lead += 1
    inconsistent = any(not any(row[:n]) and row[n] for row in rows)
    if inconsistent:
        return {'consistent': False, 'rank': len(pivot_columns),
                'augmented_rank': len(pivot_columns) + 1, 'rref': rows, 'trace': trace}
    solution = [0] * n
    for row, col in enumerate(pivot_columns):
        solution[col] = rows[row][n]
    free = [col for col in range(n) if col not in pivot_columns]
    basis = []
    for col in free:
        v = [0] * n
        v[col] = 1
        for row, pivot in enumerate(pivot_columns):
            v[pivot] = rows[row][col]
        basis.append(v)
    return {'consistent': True, 'rank': len(pivot_columns),
            'augmented_rank': len(pivot_columns), 'particular': solution,
            'basis': basis, 'free_columns': free, 'rref': rows, 'trace': trace}


def cube_matches(cube, vector):
    if not isinstance(cube, str) or any(c not in '01X' for c in cube):
        raise ValueError('A test cube must contain only 0, 1, and X.')
    vector = binary_vector(vector, 'Vector')
    if len(cube) != len(vector):
        raise ValueError('The test cube and output vector must have equal lengths.')
    return all(c == 'X' or int(c) == v for c, v in zip(cube, vector))


def cube_encode(matrix, cube):
    if not isinstance(cube, str) or any(c not in '01X' for c in cube):
        raise ValueError('A test cube must contain only 0, 1, and X.')
    matrix, width = binary_matrix(matrix)
    if len(matrix) != len(cube):
        raise ValueError('The test cube must have one position per matrix row.')
    cared = [i for i, v in enumerate(cube) if v != 'X']
    return gf2_solve([matrix[i] for i in cared], [int(cube[i]) for i in cared], width)


def lfsr(seed, length, injected=None):
    state = list(seed)
    outputs, states = [], []
    for t in range(length):
        states.append(state[:])
        outputs.append(state[0])
        u = 0 if injected is None else injected[t]
        state = [state[1], state[2], state[0] ^ state[2] ^ u]
    return {'states_before_edge': states, 'outputs': outputs, 'final_state': state}


def golomb_encode(length, m):
    if type(length) is not int or type(m) is not int or length < 0 or m < 1:
        raise ValueError('Run length must be nonnegative and m positive.')
    quotient, remainder = divmod(length, m)
    prefix = '1' * quotient + '0'
    if m == 1:
        return prefix
    width = (m - 1).bit_length()
    cutoff = (1 << width) - m
    if remainder < cutoff:
        suffix = format(remainder, f'0{width - 1}b') if width > 1 else ''
    else:
        suffix = format(remainder + cutoff, f'0{width}b')
    return prefix + suffix


def binary_stream(stream):
    if not isinstance(stream, str) or any(bit not in '01' for bit in stream):
        raise ValueError('An encoded stream must contain only 0 and 1.')


def read_binary_field(stream, pos, width):
    if pos + width > len(stream):
        raise ValueError('The encoded stream ends before the current field is complete.')
    field = stream[pos:pos + width]
    return int(field, 2) if field else 0, pos + width


def golomb_decode(stream, m, count):
    binary_stream(stream)
    if type(m) is not int or m < 1:
        raise ValueError('The Golomb parameter must be a positive integer.')
    if type(count) is not int or count < 0:
        raise ValueError('The run count must be a nonnegative integer.')
    pos, lengths = 0, []
    for _ in range(count):
        quotient = 0
        while True:
            bit, pos = read_binary_field(stream, pos, 1)
            if bit == 0:
                break
            quotient += 1
        if m == 1:
            remainder = 0
        else:
            width = (m - 1).bit_length()
            cutoff = (1 << width) - m
            remainder, pos = read_binary_field(stream, pos, width - 1)
            if remainder >= cutoff:
                following, pos = read_binary_field(stream, pos, 1)
                remainder = 2 * remainder + following - cutoff
        lengths.append(quotient * m + remainder)
    return lengths, pos


def fdr_encode(length):
    if type(length) is not int or length < 0:
        raise ValueError('Run length must be a nonnegative integer.')
    k = (length + 2).bit_length() - 1
    start = (1 << k) - 2
    return '1' * (k - 1) + '0' + format(length - start, f'0{k}b')


def fdr_decode(stream, count):
    binary_stream(stream)
    if type(count) is not int or count < 0:
        raise ValueError('The run count must be a nonnegative integer.')
    pos, lengths = 0, []
    for _ in range(count):
        k = 1
        while True:
            bit, pos = read_binary_field(stream, pos, 1)
            if bit == 0:
                break
            k += 1
        offset, pos = read_binary_field(stream, pos, k)
        lengths.append((1 << k) - 2 + offset)
    return lengths, pos


def validate_dictionary(dictionary):
    if len(dictionary) != 4:
        raise ValueError('The teaching format requires four dictionary entries.')
    for entry in dictionary:
        binary_stream(entry)
        if len(entry) != 16:
            raise ValueError('Each dictionary entry must contain sixteen bits.')


def dictionary_encode(target, dictionary):
    """Select the shortest exact, bit-modification, or raw representation.

    Bit positions are numbered from zero at the leftmost bit. A raw block is
    preferred when the modification representation has the same length.
    """
    validate_dictionary(dictionary)
    binary_stream(target)
    if len(target) != 16:
        raise ValueError('The target block must contain sixteen bits.')
    best = '10' + target
    for index, entry in enumerate(dictionary):
        positions = [i for i, (a, b) in enumerate(zip(entry, target)) if a != b]
        if not positions:
            candidate = '00' + format(index, '02b')
        elif len(positions) <= 3:
            candidate = ('01' + format(index, '02b') + format(len(positions), '02b')
                         + ''.join(format(i, '04b') for i in positions))
        else:
            continue
        if len(candidate) < len(best):
            best = candidate
    return best


def dictionary_decode(stream, dictionary):
    """Decode one block and return its sixteen bits and the consumed bit count."""
    validate_dictionary(dictionary)
    binary_stream(stream)
    mode, pos = read_binary_field(stream, 0, 2)
    if mode == 2:
        value, pos = read_binary_field(stream, pos, 16)
        return format(value, '016b'), pos
    if mode == 3:
        raise ValueError('The dictionary mode 11 is reserved.')
    index, pos = read_binary_field(stream, pos, 2)
    result = list(dictionary[index])
    if mode == 1:
        count, pos = read_binary_field(stream, pos, 2)
        positions = []
        for _ in range(count):
            position, pos = read_binary_field(stream, pos, 4)
            if position in positions:
                raise ValueError('Modification positions must be distinct.')
            positions.append(position)
            result[position] = '1' if result[position] == '0' else '0'
    return ''.join(result), pos


def prefix_decode(stream, table):
    reverse = {code: symbol for symbol, code in table.items()}
    out, current = [], ''
    for bit in stream:
        current += bit
        if current in reverse:
            out.append(reverse[current])
            current = ''
    if current:
        raise ValueError('Truncated codeword')
    return out


def signature(stream):
    """Remainder of the MSB-first input polynomial modulo x^3+x+1."""
    m2 = m1 = m0 = 0
    history = []
    for b in stream:
        m2, m1, m0 = m1, m0 ^ m2, m2 ^ int(b)
        history.append([m2, m1, m0])
    return [m2, m1, m0], history


def polynomial_remainder(stream):
    value = int(stream, 2)
    divisor = 0b1011
    while value.bit_length() >= divisor.bit_length():
        value ^= divisor << (value.bit_length() - divisor.bit_length())
    return value


def expect_value_error(function, *args):
    try:
        function(*args)
    except ValueError:
        return 1
    raise AssertionError(f'{function.__name__} accepted an invalid input.')


def run():
    matrix = [[1, 0, 0, 0], [0, 1, 0, 0], [1, 1, 0, 0],
              [0, 0, 1, 0], [0, 1, 0, 1], [1, 0, 1, 1]]
    cube = '1X0XX0'
    solution = cube_encode(matrix, cube)
    seeds = [list(s) for s in product((0, 1), repeat=4) if cube_matches(cube, matvec(matrix, s))]
    assert seeds == [[1, 1, 0, 1], [1, 1, 1, 0]]
    assert solution['rank'] == 3
    conflict = cube_encode(matrix, '111XXX')
    assert not conflict['consistent'] and conflict['rank'] == 2 and conflict['augmented_rank'] == 3
    for c in ['1XXXXX', 'X11XXX']:
        assert cube_encode(matrix, c)['consistent']
    assert not cube_encode(matrix, '111XXX')['consistent']

    empty = gf2_solve([], [], 4)
    assert empty['consistent'] and empty['rank'] == 0 and len(empty['basis']) == 4
    assert gf2_solve([[], []], [0, 0], 0)['consistent']
    assert not gf2_solve([[], []], [0, 1], 0)['consistent']
    assert gf2_solve([], [])['particular'] == []
    assert matvec([], [0, 1]) == [] and matvec([[]], []) == [0]
    assert cube_matches('', [])
    assert cube_encode([[1, 0], [0, 1]], 'XX')['free_columns'] == [0, 1]
    input_validation_checks = 0
    invalid_inputs = [
        (matvec, ([[1, 0]], [1])),
        (matvec, ([[1], [0, 1]], [1])),
        (matvec, ([[2]], [1])),
        (matvec, ([[1]], [0.5])),
        (gf2_solve, ([[1]], [0, 1])),
        (gf2_solve, ([[1, 0], [0]], [0, 1])),
        (gf2_solve, ([[1]], [2])),
        (gf2_solve, ([[1]], [0], 2)),
        (gf2_solve, ([], [], -1)),
        (cube_matches, ('111', [1])),
        (cube_matches, ('10', [1, 0, 1])),
        (cube_matches, ('1Y', [1, 0])),
        (cube_matches, ('1', [2])),
        (cube_encode, ([[1], [1]], 'X')),
        (cube_encode, ([[1], [0, 1]], 'XX')),
        (cube_encode, ([[2]], 'X')),
    ]
    for function, args in invalid_inputs:
        input_validation_checks += expect_value_error(function, *args)

    rng = random.Random(20261119)
    gf2_checks = 0
    for _ in range(400):
        n, m = rng.randint(1, 6), rng.randint(0, 8)
        a = [[rng.randrange(2) for _ in range(n)] for _ in range(m)]
        b = [rng.randrange(2) for _ in range(m)]
        solved = gf2_solve(a, b, n)
        exhaustive = [list(x) for x in product((0, 1), repeat=n) if matvec(a, x) == b]
        assert solved['consistent'] == bool(exhaustive)
        if solved['consistent']:
            assert matvec(a, solved['particular']) == b
            generated = set()
            for coefficients in product((0, 1), repeat=len(solved['basis'])):
                vector = solved['particular'][:]
                for coeff, direction in zip(coefficients, solved['basis']):
                    if coeff:
                        vector = [x ^ y for x, y in zip(vector, direction)]
                generated.add(tuple(vector))
            assert generated == set(map(tuple, exhaustive))
        gf2_checks += 1

    sequence = lfsr([1, 0, 1], 6)
    assert bits(sequence['outputs']) == '101001'
    lfsr_matrix = [[1, 0, 0], [0, 1, 0], [0, 0, 1],
                   [1, 0, 1], [1, 1, 1], [1, 1, 0]]
    for seed in product((0, 1), repeat=3):
        assert lfsr(seed, 6)['outputs'] == matvec(lfsr_matrix, seed)
    injected = lfsr([0, 0, 0], 7, [1, 0, 1, 1, 0, 0, 0])
    assert bits(injected['outputs']) == '0001100'

    lengths = [0, 1, 3, 7, 12]
    original = ''.join('0' * x + '1' for x in lengths)
    golomb = [golomb_encode(x, 4) for x in lengths]
    fdr = [fdr_encode(x) for x in lengths]
    assert len(original) == 28 and sum(map(len, golomb)) == 19 and sum(map(len, fdr)) == 20
    codec_checks = 0
    for m in range(1, 17):
        test_runs = list(range(256))
        encoded = ''.join(golomb_encode(x, m) for x in test_runs)
        decoded, consumed = golomb_decode(encoded, m, len(test_runs))
        assert decoded == test_runs and consumed == len(encoded)
        codec_checks += len(test_runs)
    test_runs = list(range(1024))
    encoded = ''.join(fdr_encode(x) for x in test_runs)
    decoded, consumed = fdr_decode(encoded, len(test_runs))
    assert decoded == test_runs and consumed == len(encoded)
    codec_checks += len(test_runs)

    assert golomb_decode('', 1, 0) == ([], 0)
    assert fdr_decode('', 0) == ([], 0)
    for m in (1, 2, 3, 5, 16):
        for length in (0, 1, 7, 12):
            code = golomb_encode(length, m)
            for end in range(len(code)):
                input_validation_checks += expect_value_error(golomb_decode, code[:end], m, 1)
    for length in (0, 1, 2, 7, 19, 31):
        code = fdr_encode(length)
        for end in range(len(code)):
            input_validation_checks += expect_value_error(fdr_decode, code[:end], 1)
    for stream in ('0X0', '002', ' 00', '00\n'):
        input_validation_checks += expect_value_error(golomb_decode, stream, 4, 1)
        input_validation_checks += expect_value_error(fdr_decode, stream, 1)
    for function, args in [
        (golomb_decode, ('0', 0, 1)),
        (golomb_decode, ('0', 1, -1)),
        (golomb_decode, ('0', 1.5, 1)),
        (fdr_decode, ('00', -1)),
        (fdr_decode, ('00', 1.5)),
        (golomb_encode, (-1, 4)),
        (fdr_encode, (-1,)),
    ]:
        input_validation_checks += expect_value_error(function, *args)

    symbols = ['0000', '0000', '1111', '0000', '0011', '1111', '0000', '1100']
    table = {'0000': '0', '1111': '10', '0011': '110', '1100': '111'}
    huffman = ''.join(table[x] for x in symbols)
    assert len(huffman) == 14 and prefix_decode(huffman, table) == symbols
    assert all(not a.startswith(b) for a in table.values() for b in table.values() if a != b)
    selective = ''.join('0' if x == '0000' else '1' + x for x in symbols)
    assert len(selective) == 24

    dictionary = ['0000111100001111', '1111000011110000',
                  '0000000000000000', '1111111111111111']
    dictionary_target = '1000111100001110'
    dictionary_code = dictionary_encode(dictionary_target, dictionary)
    dictionary_output, dictionary_consumed = dictionary_decode(dictionary_code, dictionary)
    assert dictionary_code == '01001000001111'
    assert dictionary_output == dictionary_target and dictionary_consumed == 14
    assert dictionary_encode(dictionary[0], dictionary) == '0000'
    raw_target = '0101010101010101'
    assert dictionary_encode(raw_target, dictionary) == '10' + raw_target
    three_flip_target = '111' + dictionary[0][3:]
    assert dictionary_encode(three_flip_target, dictionary) == '10' + three_flip_target
    assert dictionary_decode('010000', dictionary) == (dictionary[0], 6)
    dictionary_checks = 0
    for entry in dictionary:
        blocks = [entry]
        for first in range(16):
            single = list(entry)
            single[first] = '1' if single[first] == '0' else '0'
            blocks.append(''.join(single))
            for second in range(first + 1, 16):
                double = single[:]
                double[second] = '1' if double[second] == '0' else '0'
                blocks.append(''.join(double))
        for block in blocks:
            encoded = dictionary_encode(block, dictionary)
            assert dictionary_decode(encoded, dictionary) == (block, len(encoded))
            dictionary_checks += 1
    for _ in range(100):
        block = ''.join(str(rng.randrange(2)) for _ in range(16))
        encoded = dictionary_encode(block, dictionary)
        assert dictionary_decode(encoded, dictionary) == (block, len(encoded))
        dictionary_checks += 1
    for code in ('0000', dictionary_code, '10' + raw_target):
        for end in range(len(code)):
            input_validation_checks += expect_value_error(dictionary_decode, code[:end], dictionary)
    for invalid_code in ('11', '0X', '01' + '00' + '10' + '0000' + '0000'):
        input_validation_checks += expect_value_error(dictionary_decode, invalid_code, dictionary)
    input_validation_checks += expect_value_error(dictionary_encode, '01', dictionary)
    input_validation_checks += expect_value_error(dictionary_encode, dictionary_target, dictionary[:3])

    compact = [[1, 1, 0], [0, 1, 1]]
    assert matvec(compact, [1, 1, 0]) == [0, 1]
    assert matvec(compact, [1, 1, 1]) == [0, 0]
    good, history = signature('101101')
    fault, _ = signature('100110')
    assert good == fault
    for pattern in product('01', repeat=8):
        stream = ''.join(pattern)
        assert int(bits(signature(stream)[0]), 2) == polynomial_remainder(stream)
    error_spectrum = {bits(signature(''.join(p))[0]) for p in product('01', repeat=6)}
    alias_errors = [bits(p) for p in product((0, 1), repeat=6)
                    if any(p) and signature(bits(p))[0] == [0, 0, 0]]
    assert len(error_spectrum) == 8 and len(alias_errors) == 7

    plain_shift = (1000 + 1) * 256
    compressed_shift = (1200 + 1) * 32 + 1200 * 16
    plain_seconds = plain_shift / 20e6 + 1000 * 2 / 100e6
    compressed_seconds = compressed_shift / 20e6 + 1200 * 2 / 100e6

    report = {
        'gf2': {'matrix': matrix, 'cube': cube, 'solution': solution,
                'seeds': seeds, 'outputs': [bits(matvec(matrix, s)) for s in seeds],
                'conflicting_cube': '111XXX', 'conflict': conflict,
                'random_systems_checked_against_exhaustive_search': gf2_checks},
        'lfsr': {'example': sequence, 'matrix': lfsr_matrix, 'injected_example': injected},
        'run_length_codes': {'runs': lengths, 'original': original, 'original_bits': len(original),
                             'golomb_m4': golomb, 'golomb_bits': 19,
                             'fdr': fdr, 'fdr_bits': 20,
                             'round_trip_run_values_checked': codec_checks},
        'huffman': {'symbols': symbols, 'table': table, 'encoded': huffman,
                    'raw_bits': 32, 'compressed_bits': len(huffman), 'selective_bits': 24},
        'dictionary_bitmask': {'dictionary': dictionary, 'target': dictionary_target,
                               'modified_positions': [0, 15], 'encoded': dictionary_code,
                               'encoded_bits': len(dictionary_code), 'decoded': dictionary_output,
                               'consumed_bits': dictionary_consumed, 'exact_match_bits': 4,
                               'raw_block_bits': 18, 'three_flip_block_bits': 18,
                               'round_trip_blocks_checked': dictionary_checks},
        'response_compaction': {'matrix': compact, 'good_response': '101101',
                                 'fault_response': '100110', 'signature': bits(good),
                                 'state_history': history, 'alias_error': '001011',
                                 'six_bit_nonzero_alias_errors': alias_errors,
                                 'polynomial_checks': 256},
        'test_cost': {'uncompressed_input_bits': 1024000, 'compressed_input_bits': 230400,
                      'data_ratio': 1024000 / 230400, 'uncompressed_shift_cycles': plain_shift,
                      'compressed_shift_cycles': compressed_shift,
                      'uncompressed_ms': plain_seconds * 1000,
                      'compressed_ms': compressed_seconds * 1000,
                      'time_ratio': plain_seconds / compressed_seconds},
        'input_validation': {'invalid_inputs_rejected': input_validation_checks,
                             'empty_and_zero_dimension_cases': 8},
        'passed': True,
    }
    output = ROOT / 'checks/compression_results.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'gf2'}, ensure_ascii=False, indent=2))
    print('GF(2): 400 systems matched exhaustive search; all compression checks passed.')


if __name__ == '__main__':
    run()
