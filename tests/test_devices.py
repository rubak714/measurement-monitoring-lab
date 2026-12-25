"""Real Modbus TCP traffic on this computer, without Docker.

I set the idea and the direction. Claude, an AI assistant, wrote these tests. (Rubaiya)
"""

import socket
import struct

import pytest
from pymodbus.client import ModbusTcpClient

from measurelab.cli import explain_frame
from measurelab.config import load_register
from measurelab.gateway import Outbox, read_instrument
from measurelab.instruments import SimulatedInstrument, start_server

SPEC = load_register("config/equipment.yaml")["TEMP-01"]


@pytest.fixture
def device():
    instrument = SimulatedInstrument(SPEC)
    server = start_server(instrument, port=0)
    yield instrument, server.server_address[1]
    server.shutdown()
    server.server_close()


def test_healthy_reading(device):
    result = read_instrument("127.0.0.1", device[1])
    assert result["serial"] == SPEC.serial and result["status"] == 0
    assert 20 < result["value"] < 26


@pytest.mark.parametrize("fault, key, expected", [
    ("timeout", "error", "timeout"),
    ("sensor_open", "value", None),
    ("sensor_open", "status", 1),
    ("out_of_range", "value", 158.0),
    ("wrong_device", "serial", 999999),
])
def test_faults_arrive_at_the_gateway(device, fault, key, expected):
    device[0].set_fault(fault, 0)
    assert read_instrument("127.0.0.1", device[1], timeout=0.3)[key] == expected


def test_stale_instrument_repeats_itself(device):
    device[0].set_fault("stale", 0)
    first, second = (read_instrument("127.0.0.1", device[1]) for _ in range(2))
    assert first == second


def test_closed_port_means_no_connection():
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        port = unused.getsockname()[1]
        assert read_instrument("127.0.0.1", port) == {"error": "no_connection"}


def test_wrong_register_address_gives_a_modbus_error(device):
    client = ModbusTcpClient("127.0.0.1", port=device[1])
    assert client.connect()
    assert client.read_holding_registers(100, count=2).exception_code == 2
    assert client.read_input_registers(0, count=2).exception_code == 1
    client.close()


def test_answer_with_too_few_registers_gives_a_modbus_error(monkeypatch):
    """This once stopped the gateway, and with it every instrument behind it."""
    monkeypatch.setattr("measurelab.instruments.answer",
                        lambda request, registers: struct.pack(">BBHH", 3, 4, 1, 2))
    server = start_server(SimulatedInstrument(SPEC), port=0)
    try:
        assert read_instrument("127.0.0.1", server.server_address[1]) == {"error": "modbus_error"}
    finally:
        server.shutdown()
        server.server_close()


def test_garbage_does_not_stop_the_instrument(device):
    with socket.create_connection(("127.0.0.1", device[1])) as connection:
        connection.sendall(struct.pack(">HHHB", 1, 0, 1, 1) + b"junk")
    assert "error" not in read_instrument("127.0.0.1", device[1])


def test_outbox_keeps_order_and_marks_late_readings():
    sent = []
    outbox = Outbox(lambda topic, message: sent.append(message))
    outbox.send("t", {"n": 1}, connected=True)
    outbox.send("t", {"n": 2}, connected=False)
    outbox.send("t", {"n": 3}, connected=False)
    assert sent == [{"n": 1}]
    outbox.send("t", {"n": 4}, connected=True)
    assert sent[1:] == [{"n": 2, "buffered": True}, {"n": 3, "buffered": True}, {"n": 4}]


def test_full_outbox_drops_the_oldest():
    outbox = Outbox(None, size=2)
    for number in range(3):
        outbox.send("t", {"n": number}, connected=False)
    assert [message["n"] for _, message in outbox.waiting] == [1, 2]


def test_frames_are_explained_from_real_traffic(device):
    device[0].set_fault("out_of_range", 0)
    frames = {True: b"", False: b""}

    def trace(sending, data):
        frames[sending] += data
        return data

    read_instrument("127.0.0.1", device[1], trace=trace)
    question, reply = explain_frame(True, frames[True]), explain_frame(False, frames[False])
    assert "how many registers: 6" in question
    assert "float: 158.0000" in reply and f"serial number: {SPEC.serial}" in reply
