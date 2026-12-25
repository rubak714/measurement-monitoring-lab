"""I set the idea and the direction. Claude, an AI assistant, wrote these tests."""

import json

import pytest

from measurelab.outbox import BATCH, RESEND_SECONDS, Outbox


@pytest.fixture
def got():
    return []


@pytest.fixture
def outbox(tmp_path, got):
    return Outbox(tmp_path / "o.db", lambda topic, text: got.append(json.loads(text)))


def test_late_readings_keep_their_order_and_are_marked(outbox, got):
    for number, connected in ((1, True), (2, False), (3, False), (4, True)):
        outbox.store("t", {"ts": number})
        outbox.deliver(connected, now=number)
    assert got == [{"ts": 1}, {"ts": 2, "buffered": True}, {"ts": 3, "buffered": True}, {"ts": 4}]


def test_only_a_confirmation_removes_a_reading(outbox, got):
    """The broker may take a reading while nobody listens. Then it must be sent again."""
    outbox.store("t", {"ts": 1.25})
    outbox.deliver(True, now=0)
    outbox.deliver(True, now=RESEND_SECONDS - 1)
    assert got == [{"ts": 1.25}]
    outbox.deliver(True, now=RESEND_SECONDS)
    assert got == [{"ts": 1.25}, {"ts": 1.25, "buffered": True}]
    outbox.confirm("other", 1.25)
    assert len(outbox) == 1
    outbox.confirm("t", 1.25)
    assert len(outbox) == 0


def test_readings_survive_a_restart_of_the_gateway(tmp_path, outbox, got):
    outbox.store("t", {"ts": 1})
    outbox.deliver(True, now=0)
    outbox.db.close()
    again = Outbox(tmp_path / "o.db", lambda topic, text: got.append(json.loads(text)))
    again.deliver(True, now=0)
    assert got == [{"ts": 1}, {"ts": 1, "buffered": True}]


def test_full_bag_drops_the_oldest(tmp_path, got):
    small = Outbox(tmp_path / "s.db", lambda topic, text: got.append(json.loads(text)), size=2)
    for number in range(4):
        small.store("t", {"ts": number})
    small.deliver(True)
    assert got == [{"ts": 2}, {"ts": 3}]


def test_unconfirmed_readings_do_not_block_newer_ones(outbox, got):
    for number in range(BATCH + 5):
        outbox.store("t", {"ts": number})
    outbox.deliver(True, now=0)
    assert len(got) == BATCH
    outbox.deliver(True, now=2)
    assert len(got) == BATCH + 5


def test_a_damaged_file_does_not_stop_the_measurement(tmp_path):
    path = tmp_path / "d.db"
    path.write_bytes(b"this is not a database" * 100)
    outbox = Outbox(path, None)
    outbox.store("t", {"ts": 1})
    assert len(outbox) == 1
    assert (tmp_path / "d.damaged").exists()
