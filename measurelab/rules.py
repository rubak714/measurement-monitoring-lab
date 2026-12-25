# Code written by Claude (AI). Idea and direction: Rubaiya.
"""The thinking part: is this reading valid, and what is most likely broken?

Nothing in this file touches the network or the database, so every rule is easy to test.
"""

from collections import deque
from dataclasses import dataclass, field
from statistics import median

# Rubaiya explains: Think of a school nurse. One cough is written down. Three coughs in a row need a
# closer look. And if a whole class coughs, the nurse checks the classroom and not every child.
GATEWAY_SILENT_SECONDS = 20
INSTRUMENT_SILENT_SECONDS = 15
CLOCK_LIMIT_SECONDS = 5
SAME_FAULT_IN_A_ROW = 3     # one bad reading is noted, three in a row open an incident
SPIKES_FOR_INCIDENT = 3     # within the last 30 readings
COMPARE_READINGS = 10       # drift is judged on the median of this many readings

# code: (severity, what it means, the first thing to check)
CODES = {
    "BROKER_DOWN": ("high", "The monitor cannot reach the MQTT broker.",
                    "Check the broker service and its log. Do not touch the instruments."),
    "GATEWAY_DOWN": ("high", "The gateway is silent, so all its instruments are dark.",
                     "Check the gateway service, its power and its network first."),
    "CLOCK_WRONG": ("medium", "The gateway clock differs from the server clock.",
                    "Fix time synchronisation. The values may be fine, their timestamps are not."),
    "NO_CONNECTION": ("high", "The gateway works, but the instrument refuses the connection.",
                      "Check power, interface settings, IP address and port."),
    "TIMEOUT": ("high", "The instrument accepts the connection but does not answer.",
                "Restart the instrument interface, then check its protocol settings."),
    "MODBUS_ERROR": ("medium", "The instrument answers with a Modbus error.",
                     "Compare the register addresses with the instrument manual."),
    "NO_DATA": ("medium", "The gateway is alive but sends nothing for this instrument.",
                "Check that the gateway configuration lists the instrument."),
    "SENSOR_FAULT": ("high", "The instrument itself reports a sensor problem.",
                     "Check the sensor cable and connector, then the sensor."),
    "OUT_OF_RANGE": ("high", "The value is outside the measuring range.",
                     "Check scaling and unit first, then the sensor and the process."),
    "STALE": ("high", "The instrument repeats an old value and its sample counter stands still.",
              "Do not trust the value. Restart the instrument and watch the counter."),
    "SPIKE": ("medium", "Single values jump away and come back.",
              "Look for loose contacts, bad shielding or interference."),
    "WRONG_DEVICE": ("high", "The serial number does not match the equipment register.",
                     "Find out who swapped it, then correct cable, address or register."),
    "DISAGREEMENT": ("high", "Two instruments that measure the same thing do not agree.",
                     "Compare both with a third, independent reference before blaming one."),
}


# What we remember about one instrument. Without a memory we could never notice a repetition.
@dataclass
class InstrumentState:
    last_seen: float | None = None
    counter: int | None = None
    flags: deque = field(default_factory=lambda: deque(maxlen=30))
    good: deque = field(default_factory=lambda: deque(maxlen=10))
    suspects: list = field(default_factory=list)
    comparable: deque = field(default_factory=lambda: deque(maxlen=COMPARE_READINGS))


@dataclass
class GatewayState:
    online: bool = False
    last_heartbeat: float | None = None
    clock_error: float = 0.0


@dataclass(frozen=True)
class Problem:
    code: str
    subject: str
    evidence: str
    affected: tuple = ()


def judge(spec, state, reading, clock_ok=True):
    """Give one reading a flag and remember it. Only the flag "good" means usable."""
    flag = _judge(spec, state, reading, clock_ok)
    state.flags.append(flag)
    return flag


def _judge(spec, state, reading, clock_ok):
    if "error" in reading:
        return reading["error"]
    # Has the little counter moved since last time? If not, this is yesterday's newspaper.
    repeated = reading["counter"] == state.counter
    state.counter = reading["counter"]
    # First question: is this even the instrument we think it is?
    if reading["serial"] != spec.serial:
        return "wrong_device"
    if reading["status"] != 0 or reading["value"] is None:
        return "sensor_fault"
    if repeated:
        return "stale"
    # Now we have a fresh number from the right instrument. Is it possible at all?
    value = reading["value"]
    if not spec.min <= value <= spec.max:
        return "out_of_range"
    if state.good and abs(value - median(state.good)) > spec.max_step:
        # A real step stays at its new level, a spike does not. Three values that
        # agree with each other are accepted as the new level.
        state.suspects = [old for old in state.suspects if abs(old - value) <= spec.max_step]
        state.suspects.append(value)
        if len(state.suspects) < 3:
            return "spike"
        state.good.clear()
    state.suspects = []
    state.good.append(value)
    if not clock_ok:
        return "bad_time"
    state.comparable.append(value)
    return "good"


def find_problems(now, register, instruments, gateways, broker_connected, out_of_service=()):
    """Return the most likely causes, from the outside in.

    When a big thing is broken, the small things behind it are only victims. A dead
    gateway gives one incident that names three instruments, not four incidents.
    """
    # If the main road is closed, do not blame every single house for being quiet.
    if not broker_connected:
        return [Problem("BROKER_DOWN", "broker", "no MQTT connection", tuple(register))]

    problems = []
    for name, gateway in gateways.items():
        behind = tuple(item.id for item in register.values() if item.gateway == name)
        silent = now - (gateway.last_heartbeat or 0)
        if not gateway.online or silent > GATEWAY_SILENT_SECONDS:
            reason = "the broker reported a lost connection" if not gateway.online \
                else f"no heartbeat for {silent:.0f} s"
            problems.append(Problem("GATEWAY_DOWN", name, reason, behind))
            continue
        if abs(gateway.clock_error) > CLOCK_LIMIT_SECONDS:
            problems.append(Problem("CLOCK_WRONG", name,
                                    f"clock is off by {gateway.clock_error:.0f} s", behind))
        for asset in behind:
            if asset not in out_of_service:
                problem = _instrument_problem(now, register[asset], instruments)
                if problem:
                    problems.append(problem)

    # Only compare two thermometers when both of them are awake and trusted.
    already = {problem.subject for problem in problems}
    dark = {asset for problem in problems for asset in problem.affected}
    for spec in register.values():
        pair = {spec.id, spec.compare_with}
        if spec.compare_with and not pair & (already | dark | set(out_of_service)):
            problem = _compare(spec, instruments)
            if problem:
                problems.append(problem)
    return problems


def _instrument_problem(now, spec, instruments):
    state = instruments[spec.id]
    if state.last_seen is None or now - state.last_seen > INSTRUMENT_SILENT_SECONDS:
        return Problem("NO_DATA", spec.id, "gateway is alive, no message from this instrument")
    recent = list(state.flags)[-SAME_FAULT_IN_A_ROW:]
    if len(recent) == SAME_FAULT_IN_A_ROW and len(set(recent)) == 1:
        code = recent[0].upper()
        if code in CODES and code != "SPIKE":
            return Problem(code, spec.id, f"last {SAME_FAULT_IN_A_ROW} readings: {recent[0]}")
    spikes = state.flags.count("spike")
    if spikes >= SPIKES_FOR_INCIDENT:
        return Problem("SPIKE", spec.id, f"{spikes} spikes in the last {len(state.flags)} readings")
    return None


def _compare(spec, instruments):
    ours, other = instruments[spec.id].comparable, instruments[spec.compare_with].comparable
    if min(len(ours), len(other)) < COMPARE_READINGS:
        return None
    # Rubaiya explains: Two watches that disagree tell you that one is wrong. They do not tell you
    # which one. For that you need a third watch.
    # The median ignores a single silly value.
    difference = median(ours) - median(other)
    if abs(difference) <= spec.compare_limit:
        return None
    evidence = (f"{difference:+.2f} {spec.unit} against {spec.compare_with}, "
                f"limit is {spec.compare_limit} {spec.unit}")
    return Problem("DISAGREEMENT", spec.id, evidence, (spec.compare_with,))
