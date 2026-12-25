# 0005: The gateway keeps readings while the broker is away

**Status:** replaced by [0007](0007-receipt-from-the-reader.md) on the same day. Decided by Claude,
25 December 2026. I have not reviewed
it yet.

**Problem:** a restart of the broker should not leave a hole in the measurement data.

**Alternatives**

1. Accept the hole.
2. Let the MQTT library queue messages. This works, but nobody can see which readings came late.
3. Keep our own list in the gateway and mark each reading as `buffered`.
4. Write the list to disk.

**Decision:** number 3, with room for 10 000 messages. With three instruments and one round every
2 seconds that is almost two hours.

**Good:** the measurement keeps its original time, and a report can count late readings.

**Bad:** the list lives in memory. If the gateway restarts during a broker outage, the list is gone.
Number 4 would solve that and needs care with disk wear and broken files. When the list is full, the
oldest readings are dropped.

Messages can arrive twice. The database accepts one reading per instrument and time, so a repeated
message changes nothing.
