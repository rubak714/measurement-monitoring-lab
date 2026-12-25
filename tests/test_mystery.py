"""I set the idea and the direction. Claude, an AI assistant, wrote these tests."""

import re
import time

import pytest

from measurelab.config import INSTRUMENT_FAULTS, load_register
from measurelab.mystery import HEALTHY, SOLUTIONS, Case, play

SPEC = load_register()["VOLT-01"]


@pytest.fixture
def open_case(monkeypatch):
    """Waiting moves the clock instead of sleeping, so nine cases take seconds."""
    cases, shift, real_time = [], [0.0], time.time
    monkeypatch.setattr("time.time", lambda: real_time() + shift[0])

    def wait(seconds):
        shift[0] += seconds

    def start(fault):
        cases.append(Case(SPEC, fault, wait=wait))
        return cases[-1]

    yield start
    for case in cases:
        case.close()


def solve(case):
    """A detective who only sees the clues, never the hidden answer."""
    if "refused" in case.port_test():
        return "offline"
    if "timeout" in case.one_reading():
        return "timeout"
    status, serial, first, second = map(float, re.search(
        r"word (\d+), serial number (\d+), sample counter (\d+) .* later (\d+)",
        case.raw_registers()).groups())
    if status:
        return "sensor_open"
    if serial != SPEC.serial:
        return "wrong_device"
    if first == second:
        return "stale"
    values = [float(text) for text in case.eight_readings().split(": ")[1].split(", ")]
    if min(values) > SPEC.max:
        return "out_of_range"
    if max(values) - min(values) > 2 * SPEC.max_step:
        return "spike"
    if values[-1] - values[0] > 0.2 * SPEC.max_step:
        return "drift"
    return HEALTHY


@pytest.mark.parametrize("fault", [*INSTRUMENT_FAULTS, HEALTHY])
def test_every_case_can_be_solved_from_the_clues(open_case, fault, monkeypatch):
    # The spike is random. Here it follows a fixed pattern, so the test never depends on luck.
    pattern = iter([0.9, 0.1] * 50)
    monkeypatch.setattr("measurelab.instruments.random.random", lambda: next(pattern))
    assert solve(open_case(fault)) == fault


def test_every_fault_has_an_explanation():
    assert set(SOLUTIONS) == {*INSTRUMENT_FAULTS, HEALTHY}


@pytest.mark.parametrize("guess, solved", [("1", True), ("2", False)])
def test_a_whole_game(open_case, guess, solved):
    answers = iter(["x", "1", "1", "5", "g", "99", guess])
    lines = []
    result = play(open_case("offline"), ask=lambda question: next(answers), show=lines.append)
    assert result == (solved, 2)   # the same clue twice counts once
    before_the_guess = "\n".join(lines[:lines.index("  1  offline       "
                                                    + INSTRUMENT_FAULTS["offline"])])
    assert "offline" not in before_the_guess
