# Incident reports

All reports are from 25 December 2026, with times in UTC. Claude ran the lab in a cloud computer and
wrote the reports from the stored data and logs.

**Simulated faults,** switched on deliberately:

| Report | What it teaches |
|---|---|
| [The value that looked perfect](01-frozen-voltage.md) | a healthy number can be old |
| [Two thermometers disagree](02-temperature-drift.md) | the damage begins before the alarm |
| [Three instruments go dark](03-gateway-down.md) | look for what the victims share |

**Real defects** in the code of this project:

| Report | What it teaches |
|---|---|
| [One bad message stops the monitor](04-bad-message-crash.md) | check data at the door |
| [The test that passed by luck](05-the-lucky-test.md) | only the last one in the chain can confirm an arrival |

Use the [empty form](template.md) for new ones.
