# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""The monitor: receives readings, judges them, stores them and opens incidents.
"""

import copy
import json
import logging
import os
import queue
import time
from collections import deque

import paho.mqtt.client as mqtt
import psycopg

from .config import load_register
from .health import alive, start_logging
from .messages import parse_reading, parse_status
from .rules import CODES, GatewayState, InstrumentState, find_problems, judge

log = logging.getLogger(__name__)

# I think of the monitor as the night guard. It writes everything into the big notebook,
# and it rings the bell when something is wrong. It does not repair anything.
GRACE_SECONDS = 15   # after a start or a reconnect, give everybody time to come back


def connect_database():
    """Wait until the database answers. The address comes from the PG... variables."""
    while True:
        try:
            return psycopg.connect(autocommit=True, connect_timeout=3)
        except psycopg.OperationalError as error:
            log.warning("waiting for the database: %s", str(error).splitlines()[0])
            time.sleep(2)


def copy_register(db, register):
    """Copy the register file into the database. Calibration dates are invented only once."""
    for item in register.values():
        db.execute(
            """INSERT INTO instruments (id, name, gateway, address, serial, unit, range_min,
                   range_max, accuracy, location, calibrated_on, calibration_due)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                   current_date - %s::int, current_date - %s::int + %s::int)
               ON CONFLICT (id) DO UPDATE SET name = excluded.name, gateway = excluded.gateway,
                   address = excluded.address, serial = excluded.serial, unit = excluded.unit,
                   range_min = excluded.range_min, range_max = excluded.range_max,
                   accuracy = excluded.accuracy, location = excluded.location""",
            (item.id, item.name, item.gateway, f"{item.host}:{item.port}", item.serial, item.unit,
             item.min, item.max, item.accuracy, item.location, item.calibrated_days_ago,
             item.calibrated_days_ago, item.calibration_interval_days))


class Monitor:
    def __init__(self, register):
        self.register = register
        self.instruments = {name: InstrumentState() for name in register}
        self.gateways = {item.gateway: GatewayState() for item in register.values()}
        # The letter box. One thread puts letters in, the other one takes them out.
        self.inbox = queue.Queue()
        # A reading arrives twice when its receipt got lost. The copy only gets a new receipt.
        self.seen = {name: deque(maxlen=1000) for name in register}
        self.confirm = lambda gateway, instrument, ts: None   # replaced when MQTT is there
        self.broker_connected = False
        self.quiet_until = time.time() + GRACE_SECONDS

    # MQTT callbacks. They run in another thread, so they only put things into the inbox.

    def on_connect(self, client, userdata, flags, reason, properties):
        if reason.is_failure:
            log.error("broker refused us: %s", reason)
            return
        client.subscribe("lab/#", qos=1)
        self.quiet_until = time.time() + GRACE_SECONDS
        self.broker_connected = True

    def on_disconnect(self, client, userdata, flags, reason, properties):
        self.broker_connected = False

    def on_message(self, client, userdata, message):
        self.inbox.put((message.topic, message.payload, message.retain, time.time()))

    # Work done in the main thread.

    def handle(self, db, topic, payload, retained, received):
        """Handle one message. Broken messages are reported and skipped."""
        try:
            # The address on the letter tells me who sent it: lab / gateway / instrument.
            _, gateway, name = topic.split("/")
            if name == "receipt":   # the own words of the monitor, coming back
                return
            if name == "status":
                self.handle_status(db, gateway, parse_status(payload), retained, received)
            elif self.register[name].gateway == gateway:
                self.handle_reading(db, name, parse_reading(payload), received)
        except (ValueError, KeyError) as error:
            log.warning("skipped a broken message on %s: %r", topic, error)

    def handle_status(self, db, name, message, retained, received):
        gateway = self.gateways[name]
        gateway.online = message["state"] == "online"
        if gateway.online and not retained:   # a retained heartbeat can be hours old
            gateway.last_heartbeat = received
            gateway.clock_error = message["ts"] - received
        db.execute(
            """INSERT INTO gateways VALUES (%s, %s, to_timestamp(%s), %s)
               ON CONFLICT (name) DO UPDATE SET online = excluded.online,
                   last_heartbeat = excluded.last_heartbeat,
                   clock_error_s = excluded.clock_error_s""",
            (name, gateway.online, gateway.last_heartbeat, gateway.clock_error))

    def handle_reading(self, db, name, message, received):
        spec, state = self.register[name], self.instruments[name]
        state.last_seen = received
        if message["ts"] in self.seen[name]:
            self.confirm(spec.gateway, name, message["ts"])
            return
        before = copy.deepcopy(state)
        clock_ok = abs(self.gateways[spec.gateway].clock_error) <= 5
        # Ask the rules: can I trust this number?
        flag = judge(spec, state, message, clock_ok)
        try:
            db.execute(
                """INSERT INTO readings VALUES
                       (%s, to_timestamp(%s), to_timestamp(%s), %s, %s, %s)
                   ON CONFLICT DO NOTHING""",
                (name, message["ts"], received, message.get("value"), flag,
                 message["buffered"]))
        except psycopg.OperationalError:
            self.instruments[name] = before   # forget it, I will see this message again
            raise
        self.seen[name].append(message["ts"])
        # Only now, with the reading safely in the database, the gateway may forget it.
        self.confirm(spec.gateway, name, message["ts"])

    def evaluate(self, db):
        """Compare the problems seen now with the active incidents in the database."""
        db.execute("""INSERT INTO monitor_heartbeat VALUES (true, now())
                      ON CONFLICT (only_row) DO UPDATE SET seen_at = now()""")
        if time.time() < self.quiet_until:
            return
        parked = [row[0] for row in db.execute("SELECT id FROM instruments WHERE NOT in_service")]
        problems = {(p.code, p.subject): p for p in find_problems(
            time.time(), self.register, self.instruments, self.gateways,
            self.broker_connected, parked)}
        active = {(code, subject): number for number, code, subject in db.execute(
            "SELECT id, code, subject FROM incidents WHERE cleared_at IS NULL")}
        # New trouble that is not in the notebook yet.
        for key in problems.keys() - active.keys():
            problem = problems[key]
            db.execute(
                """INSERT INTO incidents (code, subject, severity, evidence, affected)
                   VALUES (%s, %s, %s, %s, %s)""",
                (*key, CODES[problem.code][0], problem.evidence, ", ".join(problem.affected)))
            log.warning("OPEN %s %s: %s", problem.code, problem.subject, problem.evidence)
        # Trouble in the notebook that I can no longer see. The guard notes the time. The reason
        # still has to come from a person.
        for key in active.keys() - problems.keys():
            db.execute("UPDATE incidents SET cleared_at = now() WHERE id = %s", (active[key],))
            log.info("CLEARED %s %s", *key)

    def run(self, db):
        next_check, item = 0.0, None
        while True:
            try:
                if item is None:
                    try:
                        item = self.inbox.get(timeout=0.5)
                    except queue.Empty:
                        pass
                if item is not None:
                    self.handle(db, *item)
                    item = None
                if time.monotonic() >= next_check and self.inbox.empty():
                    self.evaluate(db)
                    alive()
                    next_check = time.monotonic() + 2
            except psycopg.OperationalError as error:
                # Nothing is lost: the item in our hand and the inbox wait for the database.
                log.error("database lost: %s", str(error).splitlines()[0])
                db.close()
                db = connect_database()


def main():
    start_logging()
    register = load_register()
    db = connect_database()
    copy_register(db, register)
    monitor = Monitor(register)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="monitor")
    client.username_pw_set("monitor", os.environ["MONITOR_PASSWORD"])
    client.reconnect_delay_set(1, 4)
    client.on_connect = monitor.on_connect
    client.on_disconnect = monitor.on_disconnect
    client.on_message = monitor.on_message
    monitor.confirm = lambda gateway, instrument, ts: client.publish(
        f"lab/{gateway}/receipt", json.dumps({"instrument": instrument, "ts": ts}))
    client.connect_async(os.environ.get("MQTT_HOST", "broker"), 1883, keepalive=10)
    client.loop_start()
    monitor.run(db)


if __name__ == "__main__":
    main()
