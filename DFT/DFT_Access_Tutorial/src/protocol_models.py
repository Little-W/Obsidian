"""Executable teaching models for test-access transactions.

Registers are stored in physical TDI-to-TDO order. Each tick models one
complete TCK cycle. These models expose digital protocol behavior.
"""
from collections import deque

TAP = {
    "Test-Logic-Reset": ("Run-Test/Idle", "Test-Logic-Reset"),
    "Run-Test/Idle": ("Run-Test/Idle", "Select-DR-Scan"),
    "Select-DR-Scan": ("Capture-DR", "Select-IR-Scan"),
    "Capture-DR": ("Shift-DR", "Exit1-DR"),
    "Shift-DR": ("Shift-DR", "Exit1-DR"),
    "Exit1-DR": ("Pause-DR", "Update-DR"),
    "Pause-DR": ("Pause-DR", "Exit2-DR"),
    "Exit2-DR": ("Shift-DR", "Update-DR"),
    "Update-DR": ("Run-Test/Idle", "Select-DR-Scan"),
    "Select-IR-Scan": ("Capture-IR", "Test-Logic-Reset"),
    "Capture-IR": ("Shift-IR", "Exit1-IR"),
    "Shift-IR": ("Shift-IR", "Exit1-IR"),
    "Exit1-IR": ("Pause-IR", "Update-IR"),
    "Pause-IR": ("Pause-IR", "Exit2-IR"),
    "Exit2-IR": ("Shift-IR", "Update-IR"),
    "Update-IR": ("Run-Test/Idle", "Select-DR-Scan"),
}


def bits_msb(value, width):
    return [(value >> i) & 1 for i in range(width - 1, -1, -1)]


def bits_lsb(value, width):
    return list(reversed(bits_msb(value, width)))


def bits_value(bits):
    value = 0
    for bit in bits:
        value = (value << 1) | bit
    return value


class DataRegister:
    def __init__(self, width, value=0, writable=True):
        self.width = width
        self.value = value
        self.writable = writable
        self.shift_bits = bits_msb(value, width)

    def capture(self):
        self.shift_bits = bits_msb(self.value, self.width)

    def shift(self, tdi):
        tdo = self.shift_bits[-1]
        self.shift_bits = [int(tdi)] + self.shift_bits[:-1]
        return tdo

    def update(self):
        if self.writable:
            self.value = bits_value(self.shift_bits)


class RawInstrument:
    def __init__(self, width, value=0):
        self.width, self.value = width, value

    def capture_value(self):
        return self.value

    def update_value(self, value):
        self.value = value


class ShiftOnlyRegister(DataRegister):
    def capture(self):
        pass

    def shift(self, tdi):
        tdo = super().shift(tdi)
        self.value = bits_value(self.shift_bits)
        return tdo

    def update(self):
        pass


class SibNetwork:
    """Post-insertion example: SM, optional M, SL, optional L."""
    def __init__(self, memory=None, logic=None):
        self.instruments = {
            "M": memory or RawInstrument(8),
            "L": logic or RawInstrument(5),
        }
        self.open = {"M": 0, "L": 0}
        self.shift_bits = []
        self.captured_layout = []

    def reset_access(self):
        self.open = {"M": 0, "L": 0}
        self.shift_bits = []
        self.captured_layout = []

    def layout(self):
        layout = []
        for key in ("M", "L"):
            layout.append(("S" + key, 1))
            if self.open[key]:
                layout.append((key, self.instruments[key].width))
        return layout

    @property
    def width(self):
        return sum(width for _, width in self.layout())

    def values(self):
        return {"SM": self.open["M"], "SL": self.open["L"],
                **{k: v.capture_value() for k, v in self.instruments.items()}}

    def capture(self):
        self.captured_layout = self.layout()
        current = self.values()
        self.shift_bits = [b for key, width in self.captured_layout
                           for b in bits_msb(current[key], width)]

    def shift(self, tdi):
        tdo = self.shift_bits[-1]
        self.shift_bits = [int(tdi)] + self.shift_bits[:-1]
        return tdo

    def update(self):
        updated = self.decode_physical(self.shift_bits, self.captured_layout)
        for key in ("M", "L"):
            if key in updated:
                self.instruments[key].update_value(updated[key])
        self.open = {key: updated["S" + key] for key in ("M", "L")}

    @staticmethod
    def decode_physical(bits, layout):
        result, offset = {}, 0
        for key, width in layout:
            result[key] = bits_value(bits[offset:offset + width])
            offset += width
        return result

    def input_stream(self, **updates):
        current = self.values()
        current.update(updates)
        physical = [b for key, width in self.layout()
                    for b in bits_msb(current[key], width)]
        return list(reversed(physical))


class Jtag:
    """Four-bit tutorial IR. Nonstandard opcodes are local choices."""
    EXTEST, IDCODE, SAMPLE, IJTAG_ACCESS, BYPASS = 3, 1, 2, 10, 15

    def __init__(self, network=None):
        self.state = "Test-Logic-Reset"
        self.instruction = self.IDCODE
        self.ir_shift = bits_msb(1, 4)
        self.network = network or SibNetwork()
        self.idcode = DataRegister(32, 0x12345001, writable=False)
        self.bypass = DataRegister(1)
        self.boundary = DataRegister(8)
        self.cycles = 0
        self.trace = []

    def selected_register(self):
        if self.instruction == self.IDCODE:
            return self.idcode
        if self.instruction == self.IJTAG_ACCESS:
            return self.network
        if self.instruction in (self.EXTEST, self.SAMPLE):
            return self.boundary
        return self.bypass

    def tick(self, tms, tdi=0):
        old = self.state
        tdo = None
        if old == "Capture-IR":
            self.ir_shift = bits_msb(1, 4)
        elif old == "Shift-IR":
            tdo = self.ir_shift[-1]
            self.ir_shift = [int(tdi)] + self.ir_shift[:-1]
        elif old == "Capture-DR":
            if self.selected_register() is self.bypass:
                self.bypass.value = 0
            self.selected_register().capture()
        elif old == "Shift-DR":
            tdo = self.selected_register().shift(tdi)
        new = TAP[old][int(tms)]
        self.state = new
        if new == "Test-Logic-Reset":
            self.instruction = self.IDCODE
            self.network.reset_access()
        elif new == "Update-IR":
            self.instruction = bits_value(self.ir_shift)
        elif new == "Update-DR":
            self.selected_register().update()
        self.cycles += 1
        self.trace.append({"cycle": self.cycles, "state_before": old,
                           "tms": int(tms), "tdi": int(tdi), "tdo": tdo,
                           "state_after": new, "instruction": self.instruction})
        return tdo

    def reset(self):
        for _ in range(5):
            self.tick(1)
        self.tick(0)

    def scan(self, kind, stream):
        assert self.state == "Run-Test/Idle"
        assert kind in ("IR", "DR") and len(stream) >= 1
        before = self.cycles
        for tms in ([1, 1, 0, 0] if kind == "IR" else [1, 0, 0]):
            self.tick(tms)
        output = [self.tick(i == len(stream) - 1, bit)
                  for i, bit in enumerate(stream)]
        self.tick(1)
        self.tick(0)
        assert self.cycles - before == len(stream) + (6 if kind == "IR" else 5)
        return output

    def load_instruction(self, value):
        return self.scan("IR", bits_lsb(value, 4))

    def access_network(self, **updates):
        assert self.instruction == self.IJTAG_ACCESS
        layout = self.network.layout()
        output = self.scan("DR", self.network.input_stream(**updates))
        return self.network.decode_physical(list(reversed(output)), layout)


def shortest_tms_path(start, target):
    queue = deque([(start, [])])
    visited = {start}
    while queue:
        state, path = queue.popleft()
        if state == target:
            return path
        for bit in (0, 1):
            nxt = TAP[state][bit]
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, path + [bit]))
    raise ValueError(target)


class Wrapper:
    """Selected tutorial WIR encodings; WBY is one bit in this example."""
    WS_BYPASS, WS_EXTEST, WS_INTEST = 0, 1, 2

    def __init__(self):
        self.wir = DataRegister(4, self.WS_BYPASS)
        self.wbr = DataRegister(4)
        self.wby = ShiftOnlyRegister(1)

    def transfer(self, select_wir, value, width):
        register = self.wir if select_wir else (
            self.wby if self.wir.value == self.WS_BYPASS else self.wbr)
        assert width == register.width
        register.capture()
        output = [register.shift(bit) for bit in bits_lsb(value, width)]
        register.update()
        return bits_value(list(reversed(output)))


def march_c_minus(n):
    sequence = []
    sequence += [(a, "w", 0) for a in range(n)]
    for addresses, pair in (
        (range(n), (("r", 0), ("w", 255))),
        (range(n), (("r", 255), ("w", 0))),
        (range(n - 1, -1, -1), (("r", 0), ("w", 255))),
        (range(n - 1, -1, -1), (("r", 255), ("w", 0))),
    ):
        sequence += [(a, op, value) for a in addresses for op, value in pair]
    sequence += [(a, "r", 0) for a in range(n)]
    return sequence


def prpg_next(state):
    feedback = ((state >> 3) ^ (state >> 2)) & 1
    return ((state << 1) & 15) | feedback


def logic_response(state, fault=False):
    a, b, c, d = [(state >> i) & 1 for i in range(4)]
    lo = 0 if fault else ((a & b) ^ c)
    hi = (b | d) ^ a
    return lo | (hi << 1)


def misr_next(state, response):
    return prpg_next(state) ^ response


class BistInstrument:
    """Independent test clock advanced by run_cycles; control via scan TDR."""
    def __init__(self, kind, fault=False):
        assert kind in ("M", "L")
        self.kind, self.fault = kind, fault
        self.width = 128 if kind == "M" else 160
        self.ctrl = 0
        self.start_ack = 0
        self.clear_ack = 0
        self.abort_ack = 0
        self.busy = self.done = self.fail = self.error = self.aborted = False
        self.run_count = 0
        self.seed, self.expected, self.observed = 1, 0, 0
        self.fail_addr = 0xFFFFFFFF
        self.fail_data = 0
        self.memory = [0] * 8
        self.operations = march_c_minus(8)
        self.position = 0

    def status(self):
        return (int(self.busy) | (int(self.done) << 1) | (int(self.fail) << 2)
                | (int(self.error) << 3) | (int(self.aborted) << 4)
                | (self.start_ack << 5))

    def capture_value(self):
        value = self.ctrl | (self.status() << 32)
        if self.kind == "M":
            return value | (self.fail_addr << 64) | (self.fail_data << 96)
        return value | (self.seed << 64) | (self.expected << 96) | (self.observed << 128)

    def update_value(self, value):
        self.ctrl = value & 0xFFFFFFFF
        if self.kind == "L":
            self.seed = (value >> 64) & 0xFFFFFFFF
            self.expected = (value >> 96) & 0xFFFFFFFF

    def test_tick(self):
        clear, abort, start = (self.ctrl >> 1) & 1, (self.ctrl >> 2) & 1, self.ctrl & 1
        if clear != self.clear_ack:
            self.clear_ack = clear
            if self.busy:
                self.error = True
            else:
                self.done = self.fail = self.error = self.aborted = False
                self.fail_addr, self.fail_data = 0xFFFFFFFF, 0
        if abort != self.abort_ack:
            self.abort_ack = abort
            if self.busy:
                self.busy, self.done, self.aborted = False, False, True
        if start != self.start_ack:
            self.start_ack = start
            if self.busy:
                self.error = True
                return
            self.busy, self.done, self.fail, self.aborted = True, False, False, False
            self.run_count += 1
            self.position = 0
            self.fail_addr, self.fail_data = 0xFFFFFFFF, 0
            self.prpg, self.observed = self.seed & 15, 0
            self.expected_run = self.expected & 15
            if self.kind == "L" and self.prpg == 0:
                self.busy, self.error = False, True
            return
        if not self.busy:
            return
        if self.kind == "M":
            address, operation, data = self.operations[self.position]
            if operation == "w":
                self.memory[address] = data
                if self.fault and address == 3:
                    self.memory[address] &= 254
            else:
                actual = self.memory[address]
                if actual != data:
                    if not self.fail:
                        self.fail_addr, self.fail_data = address, actual
                    self.fail = True
            self.position += 1
            finished = self.position == len(self.operations)
        else:
            self.observed = misr_next(self.observed, logic_response(self.prpg, self.fault))
            self.prpg = prpg_next(self.prpg)
            self.position += 1
            finished = self.position == 12
            if finished:
                self.fail = self.observed != self.expected_run
        if finished:
            self.busy, self.done = False, True

    def run_cycles(self, count):
        for _ in range(count):
            self.test_tick()


class ToggleHandshake:
    """Digital two-stage request/acknowledge model with held payload."""
    def __init__(self):
        self.request = self.acknowledge = 0
        self.request_sync, self.ack_sync = [0, 0], [0, 0]
        self.payload = self.received = None
        self.accepted = 0

    def send(self, payload):
        assert self.request == self.ack_sync[1], "Previous request is still pending"
        self.payload = payload
        self.request ^= 1

    def source_tick(self):
        self.ack_sync = [self.acknowledge, self.ack_sync[0]]

    def target_tick(self):
        seen = self.request_sync[1]
        self.request_sync = [self.request, self.request_sync[0]]
        if seen != self.acknowledge:
            self.received = self.payload
            self.acknowledge = seen
            self.accepted += 1
