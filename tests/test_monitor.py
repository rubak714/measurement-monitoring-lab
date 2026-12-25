"""I set the idea and the direction. Claude, an AI assistant, wrote these tests."""

import time

import psycopg
import pytest

from measurelab.config import load_register
from measurelab.monitor import Monitor


class Notebook:
    """Stands in for the database and remembers what was written."""

    def __init__(self):
        self.lines = []

    def execute(self, query, values=()):
        self.lines.append((query, values))
        return []

    def opened(self):
        return [values[:2] for query, values in self.lines if "INSERT INTO incidents" in query]


def test_a_fresh_monitor_does_not_blame_the_broker():
    """It once opened BROKER_DOWN on every restart, before it had even tried to connect."""
    monitor, notebook = Monitor(load_register("config/equipment.yaml")), Notebook()
    monitor.evaluate(notebook)
    assert notebook.opened() == []


def test_a_missing_broker_is_reported_after_the_grace_time():
    monitor, notebook = Monitor(load_register("config/equipment.yaml")), Notebook()
    monitor.quiet_until = time.time() - 1
    monitor.evaluate(notebook)
    assert notebook.opened() == [("BROKER_DOWN", "broker")]


def test_broken_messages_are_skipped_and_nothing_is_stored():
    monitor, notebook = Monitor(load_register("config/equipment.yaml")), Notebook()
    for topic in ("lab/gateway-a/TEMP-01", "lab/gateway-a/status", "lab/nobody/status",
                  "lab/gateway-a/NOPE", "lab"):
        monitor.handle(notebook, topic, b'{"state": "online", "ts": "yesterday"}', False, 0)
    assert notebook.lines == []


def test_a_reading_that_arrives_twice_counts_once_but_gets_two_receipts():
    monitor, notebook = Monitor(load_register("config/equipment.yaml")), Notebook()
    receipts = []
    monitor.confirm = lambda *receipt: receipts.append(receipt)
    message = b'{"ts": 5, "value": 23, "status": 0, "counter": 1, "serial": 410001}'
    for _ in range(2):
        monitor.handle(notebook, "lab/gateway-a/TEMP-01", message, False, time.time())
    assert len(notebook.lines) == 1
    assert list(monitor.instruments["TEMP-01"].flags) == ["good"]
    assert receipts == [("gateway-a", "TEMP-01", 5)] * 2


def test_no_receipt_when_the_database_is_away():
    class Broken:
        def execute(self, *args):
            raise psycopg.OperationalError("gone")

    monitor = Monitor(load_register("config/equipment.yaml"))
    monitor.confirm = lambda *receipt: pytest.fail("this reading is not stored")
    message = b'{"ts": 5, "value": 23, "status": 0, "counter": 1, "serial": 410001}'
    with pytest.raises(psycopg.OperationalError):
        monitor.handle(Broken(), "lab/gateway-a/TEMP-01", message, False, time.time())
