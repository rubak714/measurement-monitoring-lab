# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""Check every MQTT message before anybody works with it.

A message comes from another machine, so it can contain anything. Before this file existed,
a single timestamp like "yesterday" could crash the monitor. The story is in
docs/incident-reports/04-bad-message-crash.md.
"""

import json
import math

# I think of this file as the doorman. Everybody has to show a ticket. A wrong ticket is turned
# away at the door, and the party inside goes on.
ERRORS = {"no_connection", "timeout", "modbus_error"}
LATEST_TIME = 4_102_444_800   # the year 2100, later than any honest timestamp


def _number(message, name, low=-math.inf, high=math.inf):
    """Return a field if it is a real, finite number inside the limits."""
    value = message.get(name)
    # In Python, True counts as the number 1. Here it does not.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} is not a number")
    try:
        possible = math.isfinite(value) and low <= value <= high
    except OverflowError:   # a whole number with hundreds of digits
        possible = False
    if not possible:
        raise ValueError(f"{name} is not possible")
    return value


def _load(payload):
    try:
        message = json.loads(payload)
    except RecursionError as error:   # thousands of brackets inside each other
        raise ValueError("the message is nested too deeply") from error
    if not isinstance(message, dict):
        raise ValueError("the message is not a JSON object")
    return message


def parse_reading(payload):
    """Return a checked reading, or raise ValueError with the reason."""
    message = _load(payload)
    reading = {"ts": _number(message, "ts", 0, LATEST_TIME),
               "buffered": message.get("buffered") is True}
    if "error" in message:
        if not isinstance(message["error"], str) or message["error"] not in ERRORS:
            raise ValueError("unknown error name")
        return reading | {"error": message["error"]}
    value = message.get("value")
    reading["value"] = None if value is None else _number(message, "value")
    for name in ("status", "counter", "serial"):
        reading[name] = _number(message, name, 0, 2**32 - 1)
    return reading


def parse_status(payload):
    """Return a checked gateway status, or raise ValueError with the reason."""
    message = _load(payload)
    if message.get("state") == "offline":
        return {"state": "offline"}
    if message.get("state") != "online":
        raise ValueError("unknown state")
    return {"state": "online", "ts": _number(message, "ts", 0, LATEST_TIME)}
