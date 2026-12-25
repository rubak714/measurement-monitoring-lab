"""I set the idea and the direction. Claude, an AI assistant, wrote these tests. (Rubaiya)"""

from collections import Counter

import pytest

from measurelab.config import load_register
from measurelab.rules import CODES, GatewayState, InstrumentState, find_problems, judge

REGISTER = load_register("config/equipment.yaml")
NOW = 1000.0


def reading(spec, value, counter, **changes):
    return {"value": value, "counter": counter, "serial": spec.serial, "status": 0, **changes}


def feed(spec, state, values, start=0):
    state.last_seen = NOW
    return [judge(spec, state, reading(spec, value, start + i)) for i, value in enumerate(values)]


@pytest.fixture
def lab():
    """A healthy lab: every instrument has ten good readings."""
    instruments = {name: InstrumentState() for name in REGISTER}
    for name, state in instruments.items():
        middle = 23.0 if name.startswith("TEMP") else (REGISTER[name].min + REGISTER[name].max) / 2
        feed(REGISTER[name], state, [middle] * 10)
    gateways = {name: GatewayState(True, NOW) for name in ("gateway-a", "gateway-b")}
    return instruments, gateways


def problems(lab, now=NOW, connected=True, parked=()):
    return {(p.code, p.subject) for p in find_problems(now, REGISTER, *lab, connected, parked)}


def test_healthy_lab_is_quiet(lab):
    assert problems(lab) == set()


@pytest.mark.parametrize("changes, flag", [
    ({"serial": 1}, "wrong_device"),
    ({"status": 1}, "sensor_fault"),
    ({"value": None}, "sensor_fault"),
    ({"value": 126.0}, "out_of_range"),
    ({"value": -41.0}, "out_of_range"),
    ({"value": 40.0}, "spike"),
    ({"counter": 9}, "stale"),
    ({}, "good"),
])
def test_flags(lab, changes, flag):
    spec = REGISTER["TEMP-01"]
    assert judge(spec, lab[0]["TEMP-01"], reading(spec, 23.0, 10) | changes) == flag


def test_steady_value_is_not_stale():
    """The same value again is fine as long as the sample counter moves."""
    assert set(feed(REGISTER["TEMP-01"], InstrumentState(), [23.0] * 20)) == {"good"}


def test_range_limits_are_still_valid():
    spec = REGISTER["VOLT-01"]
    for limit in (spec.min, spec.max):
        assert feed(spec, InstrumentState(), [limit]) == ["good"]


def test_real_step_is_accepted_after_three_readings(lab):
    flags = feed(REGISTER["TEMP-01"], lab[0]["TEMP-01"], [30.0, 30.1, 30.0, 30.1], start=10)
    assert flags == ["spike", "spike", "good", "good"]


def test_two_bad_readings_do_not_open_an_incident(lab):
    state = lab[0]["HUM-01"]
    for expected in (set(), set(), {("TIMEOUT", "HUM-01")}):
        judge(REGISTER["HUM-01"], state, {"error": "timeout"})
        assert problems(lab) == expected


def test_scattered_spikes_open_an_incident(lab):
    feed(REGISTER["TEMP-01"], lab[0]["TEMP-01"], [23, 40, 23, 60, 23, 40, 23], start=10)
    assert problems(lab) == {("SPIKE", "TEMP-01")}


def test_dead_gateway_is_one_incident_not_four(lab):
    lab[1]["gateway-a"].online = False
    for name in ("TEMP-01", "TEMP-02", "HUM-01"):
        lab[0][name].last_seen = NOW - 500
    found = find_problems(NOW, REGISTER, *lab, True)
    assert [(p.code, p.subject) for p in found] == [("GATEWAY_DOWN", "gateway-a")]
    assert set(found[0].affected) == {"TEMP-01", "TEMP-02", "HUM-01"}


def test_silent_gateway_is_down_even_if_it_claims_to_be_online(lab):
    lab[1]["gateway-b"].last_heartbeat = NOW - 21
    assert problems(lab) == {("GATEWAY_DOWN", "gateway-b")}


def test_broker_outage_hides_everything_behind_it(lab):
    lab[1]["gateway-a"].online = False
    assert problems(lab, connected=False) == {("BROKER_DOWN", "broker")}


def test_silent_instrument_behind_a_living_gateway(lab):
    lab[0]["PRES-01"].last_seen = NOW - 16
    assert problems(lab) == {("NO_DATA", "PRES-01")}


def test_wrong_clock(lab):
    lab[1]["gateway-b"].clock_error = -120
    assert problems(lab) == {("CLOCK_WRONG", "gateway-b")}
    spec = REGISTER["PRES-01"]
    assert judge(spec, lab[0]["PRES-01"], reading(spec, 700, 10), clock_ok=False) == "bad_time"


def test_drift_is_found_by_comparison(lab):
    """Every single value looks fine. Only the comparison shows the problem."""
    flags = feed(REGISTER["TEMP-01"], lab[0]["TEMP-01"], [24.0] * 10, start=10)
    assert Counter(flags) == {"good": 10}
    assert problems(lab) == {("DISAGREEMENT", "TEMP-01")}


def test_no_comparison_with_a_broken_partner(lab):
    feed(REGISTER["TEMP-01"], lab[0]["TEMP-01"], [24.0] * 10, start=10)
    for _ in range(3):
        judge(REGISTER["TEMP-02"], lab[0]["TEMP-02"], {"error": "timeout"})
    assert problems(lab) == {("TIMEOUT", "TEMP-02")}


def test_instrument_out_of_service_stays_quiet(lab):
    lab[0]["TEMP-02"].last_seen = NOW - 500
    assert problems(lab, parked=["TEMP-02"]) == set()


def test_every_error_the_gateway_can_send_has_a_code():
    assert {"NO_CONNECTION", "TIMEOUT", "MODBUS_ERROR"} <= CODES.keys()
