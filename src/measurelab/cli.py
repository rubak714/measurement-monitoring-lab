# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""The technician's laptop: look at the lab, switch faults on, and write things down.
"""

import argparse
import socket
import struct
import sys
import time

import psycopg

from .config import (
    GATEWAY_FAULTS,
    INSTRUMENT_FAULTS,
    POLL_SECONDS,
    load_register,
    read_faults,
    write_faults,
)
from .gateway import read_instrument
from .mystery import cmd_mystery
from .rules import CODES
from .uncertainty import uncertainty_budget


# This is my toolbox. Every command is one tool, and each does one small job.
def database():
    return psycopg.connect(autocommit=True, connect_timeout=3)


def table(headers, rows):
    """Print a plain text table."""
    rows = [["" if cell is None else str(cell) for cell in row] for row in rows]
    widths = [max(len(row[i]) for row in [list(headers), *rows]) for i in range(len(headers))]
    for row in [headers, ["-" * width for width in widths], *rows]:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def known_instrument(name):
    if name not in load_register():
        sys.exit(f"{name} is not in the equipment register")
    return name


def cmd_status(args):
    """Show gateways, latest readings and active incidents."""
    with database() as db:
        age = db.execute(
            "SELECT extract(epoch FROM now() - seen_at) FROM monitor_heartbeat").fetchone()
        # Who watches the guard? If the guard is asleep, say so before anything else.
        if age is None or age[0] > 15:
            print("WARNING: the monitor itself is silent. Everything below may be old.\n")
        table(["gateway", "state", "last heartbeat"], db.execute(
            """SELECT name, CASE WHEN online THEN 'online' ELSE 'OFFLINE' END,
                      coalesce(round(extract(epoch FROM now() - last_heartbeat)) || ' s ago',
                               'never') FROM gateways ORDER BY name""").fetchall())
        print()
        table(["instrument", "value", "unit", "flag", "age", "in service"], db.execute(
            """SELECT i.id, round(r.value::numeric, 3), i.unit,
                      CASE WHEN now() - r.received_at > interval '15 s'
                           THEN 'OLD VALUE' ELSE r.flag END,
                      round(extract(epoch FROM now() - r.received_at)) || ' s',
                      CASE WHEN i.in_service THEN 'yes' ELSE 'NO' END
               FROM instruments i LEFT JOIN LATERAL (
                   SELECT * FROM readings WHERE instrument_id = i.id
                   ORDER BY received_at DESC, measured_at DESC LIMIT 1) r ON true
               ORDER BY i.id""").fetchall())
        print()
        rows = db.execute("""SELECT id, severity, code, subject, evidence FROM incidents
                             WHERE cleared_at IS NULL ORDER BY id""").fetchall()
        if rows:
            table(["incident", "severity", "code", "subject", "evidence"], rows)
        else:
            print("No active incidents.")


def cmd_register(args):
    """Show the equipment register, or one instrument with its history."""
    with database() as db:
        if not args.instrument:
            table(["id", "name", "gateway", "address", "calibration due", "note", "in service"],
                  db.execute(
                """SELECT id, name, gateway, address, calibration_due,
                          CASE WHEN calibration_due < current_date THEN 'OVERDUE'
                               WHEN calibration_due < current_date + 30 THEN 'due soon'
                               ELSE '' END,
                          CASE WHEN in_service THEN 'yes' ELSE 'NO' END
                   FROM instruments ORDER BY id""").fetchall())
            print("\nAll calibration dates are simulated.")
            return
        cursor = db.execute("SELECT * FROM instruments WHERE id = %s",
                            (known_instrument(args.instrument),))
        for column, value in zip(cursor.description, cursor.fetchone()):
            print(f"{column.name:16} {value}")
        print("\nHistory")
        table(["when (UTC)", "who", "kind", "note"], db.execute(
            """SELECT to_char(written_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI'), written_by,
                      kind, note FROM equipment_log WHERE instrument_id = %s ORDER BY id""",
            (args.instrument,)).fetchall())


def write_log(db, instrument, who, kind, note):
    db.execute("""INSERT INTO equipment_log (instrument_id, written_by, kind, note)
                  VALUES (%s, %s, %s, %s)""", (instrument, who, kind, note))


def cmd_log(args):
    """Write a line into the history of an instrument."""
    with database() as db:
        write_log(db, known_instrument(args.instrument), args.by, args.kind, args.note)
    print("Saved.")


def cmd_service(args):
    """Take an instrument out of service, or bring it back."""
    with database() as db, db.transaction():
        db.execute("UPDATE instruments SET in_service = %s WHERE id = %s",
                   (args.state == "in", known_instrument(args.instrument)))
        write_log(db, args.instrument, args.by, f"service {args.state}", args.reason)
    print(f"{args.instrument} is now {args.state} of service." if args.state == "out"
          else f"{args.instrument} is back in service.")


def cmd_fault(args):
    """Switch a simulated fault on or off."""
    faults = read_faults()
    if args.target == "list":
        for title, known in (("Instruments", INSTRUMENT_FAULTS), ("Gateways", GATEWAY_FAULTS)):
            print(title)
            for name, meaning in known.items():
                print(f"  {name:13} {meaning}")
        print(f"\nActive now: {faults or 'none'}")
        return
    if args.target == "clear":
        write_faults({})
        print("All faults are off.")
        return
    register = load_register()
    if args.target in register:
        allowed = INSTRUMENT_FAULTS
    elif args.target in {item.gateway for item in register.values()}:
        allowed = GATEWAY_FAULTS
    else:
        sys.exit(f"{args.target} is neither an instrument nor a gateway")
    if args.fault == "off":
        faults.pop(args.target, None)
    elif args.fault in allowed:
        faults[args.target] = args.fault
    else:
        sys.exit(f"choose one of: {', '.join(allowed)}, off")
    write_faults(faults)
    print(f"{args.target}: {args.fault}")


def port_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=2):
            return True
    except OSError:
        return False


def cmd_check(args):
    """Walk from the sensor to the database and stop at the first broken step."""
    spec = load_register()[known_instrument(args.instrument)]
    reading = {}

    def resolves():
        try:
            return True, f"{spec.host} is {socket.gethostbyname(spec.host)}"
        except OSError:
            return False, f"{spec.host} has no address. Check DNS and the network cable."

    def tcp():
        return port_open(spec.host, spec.port), f"TCP port {spec.port} on {spec.host}"

    def modbus():
        reading.update(read_instrument(spec.host, spec.port, timeout=2))
        return "error" not in reading, reading.get("error", "the instrument answers")

    def identity():
        return reading["serial"] == spec.serial, \
            f"serial {reading['serial']}, register says {spec.serial}"

    def health():
        good = reading["status"] == 0 and reading["value"] is not None \
            and spec.min <= reading["value"] <= spec.max
        return good, f"value {reading['value']} {spec.unit}, status word {reading['status']}"

    def fresh():
        time.sleep(1.5)
        again = read_instrument(spec.host, spec.port, timeout=2)
        return again.get("counter") != reading["counter"], \
            f"sample counter {reading['counter']}, then {again.get('counter')}"

    def broker():
        return port_open("broker", 1883), "TCP port 1883 on broker"

    def gateway():
        row = db.execute("""SELECT online AND now() - last_heartbeat < interval '20 s',
                                   round(extract(epoch FROM now() - last_heartbeat))
                            FROM gateways WHERE name = %s""", (spec.gateway,)).fetchone()
        return bool(row and row[0]), f"{spec.gateway}, last heartbeat {row and row[1]} s ago"

    def stored():
        row = db.execute("""SELECT flag, round(extract(epoch FROM now() - received_at))
                            FROM readings WHERE instrument_id = %s
                            ORDER BY received_at DESC, measured_at DESC LIMIT 1""",
                         (spec.id,)).fetchone()
        return bool(row and row[0] == "good" and row[1] < 15), \
            f"last reading: flag {row and row[0]}, {row and row[1]} s old"

    # When a lamp stays dark I check the plug, then the switch, then the bulb.
    # Same here. I walk along the path and stop at the first thing that does not work.
    steps = [("name", resolves), ("port", tcp), ("protocol", modbus), ("identity", identity),
             ("value", health), ("fresh", fresh), ("broker", broker),
             ("gateway", gateway), ("stored", stored)]
    try:
        db = database()
    except psycopg.OperationalError:
        sys.exit("The database does not answer. Start with: docker compose ps db")
    with db:
        for number, (name, step) in enumerate(steps, 1):
            good, detail = step()
            print(f"{number}. {name:9} {'ok  ' if good else 'FAIL'}  {detail}")
            if not good:
                print(f"\nThe first broken step is '{name}'. Start there.")
                sys.exit(1)
    print("\nThe whole path works. If the value still looks wrong, compare it with a reference.")


def explain_frame(sending, data):
    """Turn one raw Modbus TCP message into lines that a person can read."""
    fields = [("transaction number", data[0:2]), ("protocol, always 0", data[2:4]),
              ("bytes that follow", data[4:6]), ("unit number", data[6:7]),
              ("function code", data[7:8])]
    if sending:
        fields += [("first register", data[8:10]), ("how many registers", data[10:12])]
    elif data[7] & 0x80:
        fields += [("error code", data[8:9])]
    else:
        fields += [("number of data bytes", data[8:9]), ("value, 32 bit float", data[9:13]),
                   ("status word", data[13:15]), ("sample counter", data[15:17]),
                   ("serial number", data[17:21])]
    lines = ["Gateway asks" if sending else "Instrument answers"]
    for name, raw in fields:
        meaning = (f"{struct.unpack('>f', raw)[0]:.4f}" if "float" in name
                   else int.from_bytes(raw, "big"))
        lines.append(f"  {raw.hex(' '):12} {name}: {meaning}")
    return "\n".join(lines)


def cmd_frames(args):
    """Show the raw Modbus bytes of one reading, with an explanation."""
    spec = load_register()[known_instrument(args.instrument)]
    frames = []

    def trace(sending, data):
        if data:
            frames.append((sending, data))
        return data

    result = read_instrument(spec.host, spec.port, timeout=2, trace=trace)
    answers = b"".join(data for sending, data in frames if not sending)
    for _, data in [frame for frame in frames if frame[0]]:
        print(explain_frame(True, data))
    if answers:
        print(explain_frame(False, answers))
    if "error" in result:
        print(f"Result: {result['error']}")


def cmd_incidents(args):
    """List incidents, newest first."""
    with database() as db:
        table(["id", "code", "subject", "opened (UTC)", "lasted", "state"], db.execute(
            """SELECT id, code, subject,
                      to_char(opened_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'),
                      round(extract(epoch FROM coalesce(cleared_at, now()) - opened_at)) || ' s',
                      CASE WHEN closed_at IS NOT NULL THEN 'closed'
                           WHEN cleared_at IS NOT NULL THEN 'needs a written cause'
                           ELSE 'ACTIVE' END
               FROM incidents ORDER BY id DESC LIMIT %s""", (args.limit,)).fetchall())


def cmd_incident(args):
    """Show one incident with advice."""
    with database() as db:
        cursor = db.execute("SELECT * FROM incidents WHERE id = %s", (args.id,))
        row = cursor.fetchone()
        if row is None:
            sys.exit("There is no incident with this number.")
        for column, value in zip(cursor.description, row):
            print(f"{column.name:11} {'' if value is None else value}")
        _, meaning, first = CODES[row[1]]
        print(f"\nMeaning: {meaning}\nCheck first: {first}")


def cmd_close(args):
    """Close an incident. This works only after the problem is gone."""
    with database() as db:
        # You cannot close a case while the problem is still there.
        done = db.execute(
            """UPDATE incidents SET closed_at = now(), closed_by = %s, cause = %s, action = %s
               WHERE id = %s AND cleared_at IS NOT NULL AND closed_at IS NULL""",
            (args.by, args.cause, args.action, args.id)).rowcount
    if not done:
        sys.exit("Not closed. The problem is still active, already closed, or the number is wrong.")
    print(f"Incident {args.id} is closed.")


def cmd_report(args):
    """Show how complete and how valid the data is."""
    with database() as db:
        rows = db.execute(
            """SELECT i.id, count(r.flag),
                      extract(epoch FROM now() - greatest(min(r.measured_at),
                              now() - make_interval(mins => %(m)s))) AS seconds,
                      count(r.value), count(*) FILTER (WHERE r.flag = 'good'),
                      count(*) FILTER (WHERE r.buffered)
               FROM instruments i LEFT JOIN readings r ON r.instrument_id = i.id
                    AND r.measured_at > now() - make_interval(mins => %(m)s)
               GROUP BY i.id ORDER BY i.id""", {"m": args.minutes}).fetchall()
        flags = db.execute(
            """SELECT instrument_id, flag, count(*) FROM readings
               WHERE measured_at > now() - make_interval(mins => %s) AND flag <> 'good'
               GROUP BY 1, 2 ORDER BY 1, 3 DESC""", (args.minutes,)).fetchall()
    result = []
    for name, polls, seconds, values, good, buffered in rows:
        expected = max(1, round(float(seconds or 0) / POLL_SECONDS))
        result.append([name, expected, values, f"{min(100, 100 * values / expected):.1f} %",
                       good, f"{100 * good / polls:.1f} %" if polls else "", buffered])
    print(f"Last {args.minutes} minutes\n")
    table(["instrument", "expected", "with value", "complete", "good", "good of all polls",
           "delivered late"], result)
    if flags:
        print("\nReadings that must not be used")
        table(["instrument", "flag", "count"], flags)


def cmd_uncertainty(args):
    """Work out a simple uncertainty budget from the latest good readings."""
    spec = load_register()[known_instrument(args.instrument)]
    with database() as db:
        values = [row[0] for row in db.execute(
            """SELECT value FROM readings WHERE instrument_id = %s AND flag = 'good'
               ORDER BY measured_at DESC LIMIT %s""", (spec.id, args.readings))]
    if len(values) < 2:
        sys.exit("There are not enough good readings yet.")
    budget = uncertainty_budget(values, spec.accuracy)
    print(f"{spec.id}, {budget['n']} good readings (simulated)\n")
    print(f"mean                       {budget['mean']:.4f} {spec.unit}")
    print(f"type A, from the scatter   {budget['type_a']:.4f} {spec.unit}")
    print(f"type B, from the accuracy  {budget['type_b']:.4f} {spec.unit}")
    print(f"combined                   {budget['combined']:.4f} {spec.unit}")
    print(f"\nResult: ({budget['mean']:.3f} ± {budget['expanded']:.3f}) {spec.unit}, k = 2")


def build_parser():
    parser = argparse.ArgumentParser(prog="lab", description="Simulated measurement lab")
    commands = parser.add_subparsers(required=True, metavar="command")

    def add(name, function):
        command = commands.add_parser(name, help=function.__doc__)
        command.set_defaults(function=function)
        return command

    add("status", cmd_status)
    add("register", cmd_register).add_argument("instrument", nargs="?")
    add("check", cmd_check).add_argument("instrument")
    add("frames", cmd_frames).add_argument("instrument")
    fault = add("fault", cmd_fault)
    fault.add_argument("target", help="instrument, gateway, 'list' or 'clear'")
    fault.add_argument("fault", nargs="?", default="off", help="fault name or 'off'")
    add("incidents", cmd_incidents).add_argument("--limit", type=int, default=20)
    add("incident", cmd_incident).add_argument("id", type=int)
    close = add("close", cmd_close)
    close.add_argument("id", type=int)
    close.add_argument("--cause", required=True)
    close.add_argument("--action", required=True)
    log = add("log", cmd_log)
    log.add_argument("instrument")
    log.add_argument("note")
    log.add_argument("--kind", default="inspection")
    service = add("service", cmd_service)
    service.add_argument("instrument")
    service.add_argument("state", choices=["in", "out"])
    service.add_argument("--reason", required=True)
    for command in (close, log, service):
        command.add_argument("--by", required=True, help="who did it")
    add("report", cmd_report).add_argument("--minutes", type=int, default=60)
    uncertainty = add("uncertainty", cmd_uncertainty)
    uncertainty.add_argument("instrument")
    uncertainty.add_argument("--readings", type=int, default=30)
    add("mystery", cmd_mystery).add_argument("--case", type=int, help="play a case by its number")
    return parser


def main():
    args = build_parser().parse_args()
    try:
        args.function(args)
    except psycopg.OperationalError:
        sys.exit("The database does not answer. Start with: docker compose ps db")


if __name__ == "__main__":
    main()
