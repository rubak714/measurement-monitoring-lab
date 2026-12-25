# 0007: The gateway keeps a reading until the monitor has stored it

**Status:** decided by Claude on 25 December 2026, after a [failed test](../incident-reports/05-the-lucky-test.md).
Replaces [0005](0005-buffer-in-the-gateway.md). I have not reviewed it yet.

**Problem:** the broker confirms a reading when it has taken it. After a restart it may not know any
receiver, and then a confirmed reading is lost.

**Alternatives**

1. Let the broker save its memory to disk after every change. Smaller, and it still trusts the middle of
   the chain. A full disk or a new broker brings the problem back.
2. Let the gateway wait until the monitor is online. "Online" and "has stored it" are still two
   different things.
3. A receipt from the monitor after the reading is in the database.

**Decision:** number 3. The gateway writes each reading into a small SQLite file and deletes it when the
receipt arrives. Without a receipt it sends the reading again after 10 seconds.

**Good:** one rule covers every outage behind the gateway: broker, monitor, database, or all of them. The
file survives a restart of the gateway.

**Bad:** two messages for each reading. Readings can arrive twice, so the monitor must recognise copies.
The gateway writes to its disk every 2 seconds, which matters for a device with a memory card. When the
bag is full after almost two hours, the oldest readings are dropped.

**Security:** a gateway can read only its own receipts, and only the monitor may write them.
