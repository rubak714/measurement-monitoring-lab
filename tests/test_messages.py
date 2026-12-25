"""I set the idea and the direction. Claude, an AI assistant, wrote these tests. (Rubaiya)"""

import json

import pytest

from measurelab.messages import parse_reading, parse_status

GOOD = {"ts": 1_766_000_000.5, "value": 23.1, "status": 0, "counter": 7, "serial": 410001}


def test_good_messages_pass():
    assert parse_reading(json.dumps(GOOD)) == GOOD | {"buffered": False}
    assert parse_reading(json.dumps(GOOD | {"value": None, "buffered": True}))["buffered"] is True
    assert parse_reading('{"ts": 5, "error": "timeout"}')["error"] == "timeout"
    assert parse_status('{"state": "offline"}') == {"state": "offline"}
    assert parse_status('{"state": "online", "ts": 5, "waiting": 0}')["ts"] == 5


@pytest.mark.parametrize("change", [
    {"ts": "yesterday"}, {"ts": None}, {"ts": 1e300}, {"ts": -1}, {"ts": True}, {"ts": 10**400},
    {"value": "hot"}, {"value": float("nan")}, {"value": [1]}, {"counter": "x"},
    {"serial": None}, {"status": -1}, {"error": "unknown"}, {"error": {"a": 1}},
])
def test_strange_fields_are_refused(change):
    with pytest.raises(ValueError):
        parse_reading(json.dumps(GOOD | change))


@pytest.mark.parametrize("payload", [
    b"", b"hello", b"[1, 2]", b"null", b"\xff\xfe", b'{"state": "online"}', b'{"state": 1}',
    b"[" * 100_000,
])
def test_messages_without_the_right_shape_are_refused(payload):
    for parse in (parse_reading, parse_status):
        with pytest.raises(ValueError):
            parse(payload)
