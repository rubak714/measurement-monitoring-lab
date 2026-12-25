# Technical decisions

Each record explains one choice: the problem, the alternatives, the reason and the price.

| Record | Decision | When was it explained? |
|---|---|---|
| [0001](adr/0001-technology-stack.md) | Python, MQTT, PostgreSQL, Grafana and Docker Compose | afterwards, the stack was part of the task |
| [0002](adr/0002-real-modbus-traffic.md) | Simulated instruments speak real Modbus TCP | decided during development |
| [0003](adr/0003-keep-and-flag-bad-readings.md) | Bad readings are flagged and kept | decided during development |
| [0004](adr/0004-one-cause-one-incident.md) | One cause opens one incident | decided during development |
| [0005](adr/0005-buffer-in-the-gateway.md) | The gateway keeps readings in memory while the broker is away | replaced by 0007 |
| [0006](adr/0006-separate-networks.md) | Instruments and servers live in separate networks | decided during development |
| [0007](adr/0007-receipt-from-the-reader.md) | The gateway keeps a reading until the monitor has stored it | decided after a failed test |

I chose the topic and the stack. Claude made the decisions in 0002 to 0007 while building the lab.
I have not reviewed them yet, see [AI assistance](AI_ASSISTANCE.md).
