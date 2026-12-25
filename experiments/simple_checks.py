# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""One question: is it enough to test the connection and look at the value?

    python experiments/simple_checks.py

Every instrument fault runs for five invented minutes, past three simple checks and past the real
rules of this lab. It takes a few seconds and writes docs/simple-checks.md.
"""

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, "src")

from measurelab import rules  # noqa: E402
from measurelab.config import INSTRUMENT_FAULTS, POLL_SECONDS, load_register  # noqa: E402
from measurelab.instruments import SimulatedInstrument  # noqa: E402

MINUTES = 5
HEALTHY_SECONDS = 60     # first a healthy minute, so that the rules know what is normal
CHECKS = ["Port test", "Is there a value?", "Is the value in range?", "This lab"]
SILENT = {"offline": "no_connection", "timeout": "timeout"}


def read(device, now):
    if device.fault in SILENT:
        return {"error": SILENT[device.fault]}
    value, status, counter, serial = device.measure(now)
    return {"value": value if math.isfinite(value) else None, "status": status,
            "counter": counter, "serial": serial}


def simple_checks(spec, reading):
    """What the three simple checks would say about one reading. True means: something is wrong."""
    value = reading.get("value")
    return [reading.get("error") == "no_connection", value is None,
            value is None or not spec.min <= value <= spec.max]


def run(register, name, fault):
    """Return the seconds until each check notices the fault, or None."""
    devices = {spec.id: SimulatedInstrument(spec) for spec in register.values()}
    states = {asset: rules.InstrumentState() for asset in register}
    noticed = [None] * len(CHECKS)
    for poll in range(int((HEALTHY_SECONDS + 60 * MINUTES) / POLL_SECONDS)):
        now = poll * POLL_SECONDS
        since = now - HEALTHY_SECONDS
        devices[name].set_fault(fault if since >= 0 else None, now)
        for spec in register.values():
            reading = read(devices[spec.id], now)
            rules.judge(spec, states[spec.id], reading)
            states[spec.id].last_seen = now
            if spec.id == name:
                found = simple_checks(spec, reading)
        gateways = {spec.gateway: rules.GatewayState(True, now) for spec in register.values()}
        found.append(bool(rules.find_problems(now, register, states, gateways, True)))
        if since < 0:
            assert not any(found), "a healthy instrument must not raise an alarm"
        noticed = [since if old is None and new and since >= 0 else old
                   for old, new in zip(noticed, found, strict=True)]
    return noticed


def report(rows):
    lines = [
        "# Is a simple check enough?",
        "",
        "<!-- Written by experiments/simple_checks.py. Do not edit the numbers by hand. -->",
        "",
        "The first idea is always: test the connection, look at the value, done. So every fault ran",
        f"for {MINUTES} invented minutes past three simple checks, and past the rules of this lab.",
        "",
        "| Fault | " + " | ".join(CHECKS) + " |",
        "|---" * (len(CHECKS) + 1) + "|",
    ]
    for title, noticed in rows:
        cells = ["not noticed" if s is None else f"after {s:.0f} s" for s in noticed]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    faults = rows[:len(INSTRUMENT_FAULTS)]
    counts = [sum(row[1][i] is not None for row in faults) for i in range(len(CHECKS))]
    lines += [
        f"| **Noticed, of the first {len(faults)} rows** | "
        + " | ".join(f"**{count}**" for count in counts) + " |",
        "",
        "\"After 0 s\" means with the first reading. The lab is slower there on purpose: it waits for",
        "three bad readings in a row, so that one lost answer does not wake anybody up.",
        "",
        "## What I take from it",
        "",
        "- A port test only proves that somebody opens the door.",
        "- The faults that a simple check misses are the ones that still show a normal number.",
        "- They are found with something the value itself does not contain: a serial number, a sample",
        "  counter, the readings before it, or a second instrument.",
        "- The last row is a real gap in this lab. The voltage is measured only once, so its drift is not",
        "  noticed here. A better limit does not help. A second instrument or a calibration does.",
        "",
        "The faults and the rules were written together, so the last column is no promise for a real",
        "laboratory.",
        "",
        "```bash",
        "python experiments/simple_checks.py",
        "```",
    ]
    return "\n".join(lines) + "\n"


def results():
    random.seed(1)   # the same noise every time, so a test can compare the page with the code
    register = load_register()
    rows = [(f"`{fault}`, {meaning}", run(register, "TEMP-01", fault))
            for fault, meaning in INSTRUMENT_FAULTS.items()]
    rows.append(("`drift` of the voltage, which nothing else measures",
                 run(register, "VOLT-01", "drift")))
    return report(rows)


def main():
    text = results()
    Path("docs/simple-checks.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
