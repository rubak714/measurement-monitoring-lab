# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""The gateway: reads instruments over Modbus TCP and sends the readings on over MQTT.

The gateway keeps every reading in a file until the monitor confirms that it is stored.
"""

import json
import logging
import math
import os
import queue
import struct
import time

import paho.mqtt.client as mqtt
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException

from .config import HEARTBEAT_SECONDS, POLL_SECONDS, load_register, read_faults
from .health import alive, start_logging
from .outbox import Outbox

log = logging.getLogger(__name__)

# I see the gateway as an interpreter between two people. The instruments only speak
# Modbus, the server only speaks MQTT, and the gateway stands in the middle and translates.

def read_instrument(host, port, timeout=0.5, trace=None):
    """Read one instrument. Returns a dictionary with the reading or with an error name.

    trace is called with (sending, raw bytes) for every message, see "lab frames".
    """
    client = ModbusTcpClient(host, port=port, timeout=timeout, retries=0, trace_packet=trace)
    try:
        # Knock on the door. If nobody opens, there is no point in asking a question.
        if not client.connect():
            return {"error": "no_connection"}
        reply = client.read_holding_registers(0, count=6)
        # A device may also answer with too few boxes. That must not stop the whole round.
        if reply.isError() or len(reply.registers) != 6:
            return {"error": "modbus_error"}
        # Six boxes come back. Put them together again into four things we understand.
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


def main():
    start_logging()
    name = os.environ["GATEWAY_NAME"]
    mine = [item for item in load_register().values() if item.gateway == name]
    status_topic = f"lab/{name}/status"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=name)
    client.username_pw_set(name, os.environ["GATEWAY_PASSWORD"])
    client.reconnect_delay_set(1, 4)
    # Last will: the broker publishes this for us if we vanish without saying goodbye.
    client.will_set(status_topic, json.dumps({"state": "offline"}), qos=1, retain=True)
    receipts = queue.SimpleQueue()

    def on_connect(client, userdata, flags, reason, properties):
        log.info("broker: %s", reason)
        client.subscribe(f"lab/{name}/receipt")

    client.on_connect = on_connect
    client.on_message = lambda c, u, message: receipts.put(message.payload)
    client.on_disconnect = lambda c, u, f, reason, p: log.warning("broker lost: %s", reason)
    client.connect_async(os.environ.get("MQTT_HOST", "broker"), 1883, keepalive=10)
    client.loop_start()

    outbox = Outbox(os.environ.get("OUTBOX_FILE", "/outbox/letters.db"),
                    lambda topic, text: client.publish(topic, text))
    if len(outbox):
        log.info("found %d readings from before the restart", len(outbox))
    next_heartbeat = 0.0
    log.info("%s reads %s", name, ", ".join(item.id for item in mine))
    while True:
        started = time.monotonic()
        clock_error = -120 if read_faults().get(name) == "clock" else 0
        if started >= next_heartbeat and client.is_connected():
            heartbeat = {"state": "online", "ts": time.time() + clock_error,
                         "waiting": len(outbox)}
            client.publish(status_topic, json.dumps(heartbeat), qos=0, retain=True)
            next_heartbeat = started + HEARTBEAT_SECONDS
        # First tear up the copies of everything that arrived safely.
        while not receipts.empty():
            try:
                receipt = json.loads(receipts.get())
                outbox.confirm(f"lab/{name}/{receipt['instrument']}", receipt["ts"])
            except (ValueError, KeyError, TypeError) as error:
                log.warning("skipped a broken receipt: %r", error)
        # Walk the round: ask every instrument one after the other.
        for item in mine:
            reading = {"ts": time.time() + clock_error, **read_instrument(item.host, item.port)}
            outbox.store(f"lab/{name}/{item.id}", reading)
        outbox.deliver(client.is_connected())
        # Sleep only for the time that is left, so the round starts every 2 seconds.
        alive()
        time.sleep(max(0.0, POLL_SECONDS - (time.monotonic() - started)))


if __name__ == "__main__":
    main()
