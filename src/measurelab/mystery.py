# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""A detective game: one instrument, one hidden fault, five clues.

It needs no Docker. The instrument runs inside this program and still speaks real Modbus.
"""

import contextlib
import random
import socket
import time

from .config import INSTRUMENT_FAULTS, load_register
from .gateway import read_instrument
from .instruments import SimulatedInstrument, start_server

HOST = "127.0.0.1"
HEALTHY = "nothing"

# What each fault leaves behind, and the lie it tells first.
SOLUTIONS = {
    "offline": "The port refuses the connection, so there is no value to argue about.",
    "timeout": "The port is open, so a port test alone says that all is well. Only a real "
               "question shows the silence.",
    "sensor_open": "The network works. Status word 1 says that the sensor circuit is open.",
    "out_of_range": "The status word says healthy, but the register says that this value is "
                    "outside the range.",
    "stale": "The value looks perfect. The sample counter does not move, so it is always the "
             "same old answer.",
    "spike": "One reading can look normal. Only several in a row show the jumps.",
    "drift": "Every single value is believable. Only several in a row show the direction.",
    "wrong_device": "Everything answers and looks healthy, but the serial number is not the one "
                    "in the register.",
    HEALTHY: "The instrument is healthy. Proving that is also part of the job.",
}


class Case:
    """One instrument with one hidden fault. The clues only show what a technician could see."""

    def __init__(self, spec, fault, wait=time.sleep):
        self.spec, self.fault, self.wait = spec, fault, wait
        self.instrument = SimulatedInstrument(spec)
        now = time.time()
        # A drift needs a head start, otherwise there is nothing to see yet.
        self.instrument.set_fault(None if fault == HEALTHY else fault,
                                  now - 20 if fault == "drift" else now)
        # Port 0 means: take any free port.
        self.server = start_server(self.instrument, port=0)
        self.port = self.server.server_address[1]
        if fault == "offline":
            self.close()

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def read(self):
        return read_instrument(HOST, self.port, timeout=0.5)

    def port_test(self):
        try:
            with socket.create_connection((HOST, self.port), timeout=1):
                return "The port is open."
        except OSError:
            return "The connection is refused."

    def one_reading(self):
        reading = self.read()
        if "error" in reading:
            return f"No value. The gateway reports: {reading['error']}"
        if reading["value"] is None:
            return "The instrument answers, but the place for the value is empty."
        return f"Value {reading['value']} {self.spec.unit}"

    def eight_readings(self):
        values = []
        for number in range(8):
            if number:
                self.wait(1)
            reading = self.read()
            value = reading.get("value")
            values.append(reading.get("error", "empty") if value is None else str(value))
        return f"One per second, in {self.spec.unit}: " + ", ".join(values)

    def raw_registers(self):
        first = self.read()
        if "error" in first:
            return f"No registers. The gateway reports: {first['error']}"
        self.wait(1.5)
        second = self.read()
        return (f"Status word {first['status']}, serial number {first['serial']}, sample counter "
                f"{first['counter']} and 1.5 seconds later {second.get('counter')}")

    def register_entry(self):
        spec = self.spec
        return (f"{spec.name}, serial number {spec.serial}, "
                f"range {spec.min} to {spec.max} {spec.unit}, "
                f"biggest believable step {spec.max_step} {spec.unit}")

    def clues(self):
        return [("Test the port", self.port_test), ("Read one value", self.one_reading),
                ("Read eight values, one per second", self.eight_readings),
                ("Look at the raw registers, twice", self.raw_registers),
                ("Open the equipment register", self.register_entry)]


def play(case, ask=input, show=print):
    """Run one game. Returns (solved, number of different clues used)."""
    clues = case.clues()
    suspects = [*INSTRUMENT_FAULTS, HEALTHY]
    used = set()
    show(f"\nSomebody calls: \"{case.spec.id} looks strange. Can you have a look?\"")
    show("Collect clues, then name the fault. Fewer clues are better, a wrong answer is worse.")
    while True:
        show("")
        for number, (title, _) in enumerate(clues, 1):
            show(f"  {number}  {title}{'  (seen)' if number in used else ''}")
        show("  g  I know what it is")
        choice = ask("\nYour choice: ").strip().lower()
        if choice == "g":
            break
        if choice in {str(number) for number in range(1, len(clues) + 1)}:
            used.add(int(choice))
            show(f"\n> {clues[int(choice) - 1][1]()}")
        else:
            show("Please type a number from the list, or g.")
    show("")
    for number, name in enumerate(suspects, 1):
        show(f"  {number}  {name:13} {INSTRUMENT_FAULTS.get(name, 'the instrument is healthy')}")
    while True:
        choice = ask("\nThe number of the fault: ").strip()
        if choice in {str(number) for number in range(1, len(suspects) + 1)}:
            break
        show("Please type a number from the list.")
    solved = suspects[int(choice) - 1] == case.fault
    show(f"\n{'Solved' if solved else 'Not this time'}. It was: {case.fault}. "
         f"You used {len(used)} of {len(clues)} clues.")
    show(SOLUTIONS[case.fault])
    return solved, len(used)


def cmd_mystery(args):
    """Play detective: find a hidden fault. Works without Docker."""
    # The same number gives the same case, so two people can compare how they solved it.
    number = random.randrange(1000) if args.case is None else args.case
    chance = random.Random(number)
    spec = chance.choice(list(load_register().values()))
    case = Case(spec, chance.choice([*INSTRUMENT_FAULTS, HEALTHY]))
    print(f"Case {number}")
    try:
        with contextlib.suppress(EOFError, KeyboardInterrupt):
            play(case)
    finally:
        case.close()
