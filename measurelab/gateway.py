"""The gateway: reads instruments over Modbus TCP and sends the readings on over MQTT.

If the broker is away, the gateway keeps the readings and delivers them later.

Code written by Claude (AI). Idea and direction: Rubaiya.
"""

import json
import logging
import math
import os
import struct
import time
from collections import deque

import paho.mqtt.client as mqtt
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException

from .config import HEARTBEAT_SECONDS, POLL_SECONDS, load_register, read_faults

BUFFER_SIZE = 10_000   # oldest readings are dropped first when the buffer is full


# The library prints raw bytes on every failed read. The incident already says it better.
logging.getLogger("pymodbus").setLevel(logging.CRITICAL)


def read_instrument(host, port, timeout=0.5, trace=None):
    """Read one instrument. Returns a dictionary with the reading or with an error name.

    trace is called with (sending, raw bytes) for every message, see "lab frames".
    """
    client = ModbusTcpClient(host, port=port, timeout=timeout, retries=0, trace_packet=trace)
    try:
        if not client.connect():
            return {"error": "no_connection"}
        reply = client.read_holding_registers(0, count=6)
        if reply.isError():
            return {"error": "modbus_error"}
        value, status, counter, serial = struct.unpack(
            ">fHHI", struct.pack(">6H", *reply.registers))
        return {
            "value": round(value, 4) if math.isfinite(value) else None,
            "status": status, "counter": counter, "serial": serial,
        }
    except ConnectionException:
        return {"error": "no_connection"}
    except ModbusException:
        return {"error": "timeout"}
    finally:
        client.close()


class Outbox:
    """Send now if possible, otherwise keep the message and mark it as buffered."""

    def __init__(self, publish, size=BUFFER_SIZE):
        self.publish = publish
        self.waiting = deque(maxlen=size)

    def send(self, topic, message, connected):
        if connected:
            self.flush()
            self.publish(topic, message)
        else:
            self.waiting.append((topic, {**message, "buffered": True}))

    def flush(self):
        while self.waiting:
            self.publish(*self.waiting.popleft())


def main():
    name = os.environ["GATEWAY_NAME"]
    mine = [item for item in load_register().values() if item.gateway == name]
    status_topic = f"lab/{name}/status"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=name)
    client.username_pw_set(name, os.environ["GATEWAY_PASSWORD"])
    client.reconnect_delay_set(1, 4)
    # Last will: the broker publishes this for us if we vanish without saying goodbye.
    client.will_set(status_topic, json.dumps({"state": "offline"}), qos=1, retain=True)
    client.on_connect = lambda c, u, f, reason, p: print(f"broker: {reason}", flush=True)
    client.on_disconnect = lambda c, u, f, reason, p: print(f"broker lost: {reason}", flush=True)
    client.connect_async(os.environ.get("MQTT_HOST", "broker"), 1883, keepalive=10)
    client.loop_start()

    outbox = Outbox(lambda topic, message: client.publish(topic, json.dumps(message), qos=1))
    next_heartbeat = 0.0
    print(f"{name} reads {', '.join(item.id for item in mine)}", flush=True)
    while True:
        started = time.monotonic()
        clock_error = -120 if read_faults().get(name) == "clock" else 0
        if started >= next_heartbeat and client.is_connected():
            heartbeat = {"state": "online", "ts": time.time() + clock_error,
                         "waiting": len(outbox.waiting)}
            client.publish(status_topic, json.dumps(heartbeat), qos=0, retain=True)
            next_heartbeat = started + HEARTBEAT_SECONDS
        for item in mine:
            reading = {"ts": time.time() + clock_error, **read_instrument(item.host, item.port)}
            outbox.send(f"lab/{name}/{item.id}", reading, client.is_connected())
        time.sleep(max(0.0, POLL_SECONDS - (time.monotonic() - started)))


if __name__ == "__main__":
    main()
