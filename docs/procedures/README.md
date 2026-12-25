# Procedures

Short instructions for one problem each. They all have the same shape: what you see, what to
check, how to fix it, and how to prove that it is fixed.

| Procedure | Use it when |
|---|---|
| [Start, stop and daily check](01-start-and-daily-check.md) | you begin or end the day |
| [Instrument does not answer](02-instrument-does-not-answer.md) | `NO_CONNECTION`, `TIMEOUT`, `MODBUS_ERROR`, `NO_DATA` |
| [Readings are invalid](03-invalid-readings.md) | `SENSOR_FAULT`, `OUT_OF_RANGE`, `STALE`, `SPIKE`, `DISAGREEMENT`, `WRONG_DEVICE` |
| [Gateway problems](04-gateway.md) | `GATEWAY_DOWN`, `CLOCK_WRONG` |
| [Broker, database or monitor](05-server-side.md) | `BROKER_DOWN`, empty dashboard, silent monitor |
| [Add, remove or swap an instrument](06-equipment-changes.md) | the equipment changes |

## Four habits

1. **Look before you touch.** Write down what you see first. A restart can delete the evidence.
2. **Work from the outside in.** If three instruments fail together, look at what they share.
3. **Change one thing at a time**, then check again.
4. **Finish on paper.** The job is done when cause and action are written down.

On Windows, type `lab` instead of `./lab`. Everything else is the same.
