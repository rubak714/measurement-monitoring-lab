# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""Simulated instruments that speak real Modbus TCP.

Every instrument listens on its own port and offers six holding registers:

    0 and 1   measured value, 32 bit float, high word first
    2         status word, 0 means healthy and 1 means sensor circuit open
    3         sample counter, goes up once per second while the instrument works
    4 and 5   serial number, 32 bit integer, high word first
"""

import logging
import math
import random
import socketserver
import struct
import threading
import time

from .config import load_register, read_faults
from .health import alive, start_logging

log = logging.getLogger(__name__)

# I picture six little boxes on a shelf. If you ask politely for boxes 0 to 5, the
# instrument reads out what is inside. That is all Modbus does.
REGISTER_COUNT = 6


def true_value(instrument_id, now):
    """The invented physical truth. Both chamber thermometers share the same one."""
    # A slow wave, so the numbers move like a room that warms up and cools down.
    if instrument_id.startswith("TEMP"):
        return 23.0 + 1.5 * math.sin(now / 300)
    return {
        "HUM-01": 45.0 + 4.0 * math.sin(now / 420),
        "PRES-01": 1008.0 + 3.0 * math.sin(now / 1800),
        "VOLT-01": 12.0 + 0.05 * math.sin(now / 60),
        "CURR-01": 1.5 + 0.1 * math.sin(now / 90),
    }[instrument_id]


class SimulatedInstrument:
    """One instrument: it knows its value, its fault and how to fill its registers."""

    def __init__(self, spec):
        self.spec = spec
        self.fault = None
        self.fault_since = 0.0
        self.frozen = None

    def set_fault(self, fault, now):
        if fault == self.fault:
            return
        self.frozen = self.measure(now) if fault == "stale" else None
        self.fault, self.fault_since = fault, now

    def measure(self, now):
        """Return (value, status word, sample counter, serial number)."""
        # I compare it with a stopped clock, which still shows a time. It even looks right. This is
        # the fault where the instrument falls asleep and keeps repeating its last answer.
        if self.frozen:
            return self.frozen
        spec = self.spec
        # Nobody measures the same thing twice and gets exactly the same number.
        value = random.gauss(true_value(spec.id, now), spec.accuracy / 6)
        status, serial = 0, spec.serial
        if self.fault == "sensor_open":
            value, status = math.nan, 1
        elif self.fault == "out_of_range":
            value = spec.max + 0.2 * (spec.max - spec.min)
        elif self.fault == "spike" and random.random() < 0.4:
            value += 5 * spec.max_step
        # Drift is a clock that loses a little every day. No single look at it seems wrong.
        elif self.fault == "drift":
            value += 0.05 * spec.max_step * (now - self.fault_since)
        elif self.fault == "wrong_device":
            serial = 999999
        return value, status, int(now) & 0xFFFF, serial

    def registers(self, now):
        value, status, counter, serial = self.measure(now)
        return struct.unpack(">6H", struct.pack(">fHHI", value, status, counter, serial))


def answer(request, registers):
    """Build the Modbus answer for one request (function code, address, count)."""
    function, address, count = struct.unpack(">BHH", request[:5])
    # We only know one kind of question: "please read your boxes".
    if function != 3:
        return struct.pack(">BB", function | 0x80, 1)   # illegal function
    if count < 1 or address + count > REGISTER_COUNT:
        return struct.pack(">BB", function | 0x80, 2)   # illegal data address
    words = registers[address:address + count]
    return struct.pack(f">BB{count}H", function, 2 * count, *words)


class ModbusHandler(socketserver.BaseRequestHandler):
    def receive(self, size):
        data = b""
        while len(data) < size:
            part = self.request.recv(size - len(data))
            if not part:
                raise ConnectionError
            data += part
        return data

    def handle(self):
        try:
            while True:
                transaction, protocol, length, unit = struct.unpack(">HHHB", self.receive(7))
                if protocol != 0 or not 6 <= length <= 254:
                    return
                request = self.receive(length - 1)
                if self.server.instrument.fault == "timeout":
                    # The door is open, somebody is home, and nobody says a word.
                    continue   # heard the question, stays silent
                body = answer(request, self.server.instrument.registers(time.time()))
                header = struct.pack(">HHHB", transaction, 0, len(body) + 1, unit)
                self.request.sendall(header + body)
        except OSError:
            return


class ModbusServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, instrument, port=None):
        self.instrument = instrument
        super().__init__(("", instrument.spec.port if port is None else port), ModbusHandler)


def start_server(instrument, port=None):
    server = ModbusServer(instrument, port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    start_logging()
    instruments = [SimulatedInstrument(spec) for spec in load_register().values()]
    servers = {}
    log.info("simulating %d instruments", len(instruments))
    while True:
        faults = read_faults()
        for instrument in instruments:
            name = instrument.spec.id
            instrument.set_fault(faults.get(name), time.time())
            # Offline means that the door is locked. So we really close the port.
            should_listen = instrument.fault != "offline"
            if should_listen and name not in servers:
                servers[name] = start_server(instrument)
            elif not should_listen and name in servers:
                server = servers.pop(name)
                server.shutdown()
                server.server_close()   # from now on the port refuses connections
        alive()
        time.sleep(0.5)


if __name__ == "__main__":
    main()
