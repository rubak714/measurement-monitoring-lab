# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""Shared settings: the equipment register, the timing values and the fault file.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path

import yaml

# I think of this file as the class register. It knows every child by name, where each one
# sits, and what is normal for each of them.

POLL_SECONDS = 2.0        # how often a gateway reads each instrument
HEARTBEAT_SECONDS = 5.0   # how often a gateway says "I am alive"

# These are the tricks we can play on the lab. The left word is what you type.
INSTRUMENT_FAULTS = {
    "offline": "the instrument refuses connections, like a unit without power on its interface",
    "timeout": "the instrument accepts the connection but never answers",
    "sensor_open": "the instrument answers and reports a broken sensor circuit",
    "out_of_range": "the value is outside the measuring range",
    "stale": "the instrument repeats its last value and its sample counter stops",
    "spike": "single values jump far away and come back",
    "drift": "the value slowly moves away from the truth",
    "wrong_device": "a different instrument answers at this address",
}
GATEWAY_FAULTS = {"clock": "the gateway clock is 120 seconds behind"}


# One line of the class register. Frozen means that nobody can scribble in it later.
@dataclass(frozen=True)
class Instrument:
    id: str
    name: str
    gateway: str
    host: str
    port: int
    serial: int
    unit: str
    min: float
    max: float
    accuracy: float
    max_step: float
    location: str
    calibrated_days_ago: int
    calibration_interval_days: int
    compare_with: str | None = None
    compare_limit: float | None = None


def load_register(path=None):
    """Read the equipment register and return {instrument id: Instrument}."""
    path = Path(path or os.environ.get("REGISTER_FILE", "config/equipment.yaml"))
    items = yaml.safe_load(path.read_text(encoding="utf-8"))["instruments"]
    register = {item["id"]: Instrument(**item) for item in items}
    # Two children with the same name? Better to stop now than to mix them up all day.
    if len(register) != len(items):
        raise ValueError("two instruments share the same id")
    for item in register.values():
        if item.min >= item.max:
            raise ValueError(f"{item.id}: min must be below max")
        if item.compare_with and item.compare_with not in register:
            raise ValueError(f"{item.id}: compare_with names an unknown instrument")
    return register


def _fault_file():
    return Path(os.environ.get("STATE_DIR", "/state")) / "faults.json"


def read_faults():
    """Return the faults that are switched on right now, as {instrument or gateway: fault}."""
    try:
        return json.loads(_fault_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def write_faults(faults):
    """Save the faults. The rename makes sure nobody ever reads half a file."""
    target = _fault_file()
    # Write on a fresh sheet first, then swap the sheets in one move.
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(faults), encoding="utf-8")
    temporary.replace(target)
