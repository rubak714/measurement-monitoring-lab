# 0002: Simulated instruments speak real Modbus TCP

**Status:** decided by Claude during development, 25 December 2026. I have not reviewed
it yet.

**Problem:** the easy way is a script that invents numbers and publishes them over MQTT. Then there is
no gateway, no port that can refuse a connection, and nothing to diagnose.

**Alternatives**

1. A script that publishes random numbers over MQTT.
2. The simulator that comes with the pymodbus library.
3. A small Modbus TCP server in this project, read by the pymodbus client.

**Decision:** number 3. The server part is about 60 lines. The gateway reads it with an independent,
widely used client, so mistakes in the understanding of the protocol show up at once.

**Good:** closed ports, silence and wrong answers are real network behaviour. `lab frames` can show
the real bytes. The gateway could read a real device with the same register list.

**Bad:** the server knows only one function code, reading holding registers. It is made for learning
and not for production. All instruments share one container and differ only by port.

**Security:** Modbus TCP has no login and no encryption. That is one reason for
[separate networks](0006-separate-networks.md).
