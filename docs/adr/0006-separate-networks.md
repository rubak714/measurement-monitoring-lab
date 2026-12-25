# 0006: Instruments and servers live in separate networks

**Status:** decided by Claude during development, 25 December 2026. Not yet reviewed by Rubaiya.

**Problem:** Modbus TCP has no password. Everybody who can reach an instrument can talk to it.

**Alternatives**

1. One network for everything. Simple, and one infected server reaches every instrument.
2. Two networks, connected only by the gateways.
3. Two networks and a firewall with rules for each connection.

**Decision:** number 2, with Docker networks. The `laptop` service is the exception, because a
technician has to test both sides.

**Good:** the monitor cannot reach an instrument, and an instrument cannot reach the database. The
security check proves both.

**Bad:** the laptop is a bridge between both networks. In a real building it should be connected only
while somebody works with it. There is also no firewall between the services inside one network.
