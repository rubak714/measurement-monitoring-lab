# Troubleshooting

## Where do I start?

```mermaid
flowchart TD
  A["Something looks wrong<br/>./lab status"] --> B{"Is the monitor silent?"}
  B -- yes --> S["Broker, database or monitor"]
  B -- no --> C{"BROKER_DOWN?"}
  C -- yes --> S
  C -- no --> D{"Is a whole gateway dark<br/>or its clock wrong?"}
  D -- yes --> G["Gateway problems"]
  D -- no --> E{"Does the instrument answer?<br/>./lab check ID"}
  E -- no --> N["Instrument does not answer"]
  E -- yes --> F{"Can I trust the number?"}
  F -- no --> V["Readings are invalid"]
  F -- yes --> O["Look at the process itself"]
```

## Procedures

They all have the same shape: what you see, what to check, how to fix it, and how to prove that it
is fixed.

| Procedure | Use it for |
|---|---|
| [Start, stop and daily check](procedures/01-start-and-daily-check.md) | the beginning and end of a day |
| [Instrument does not answer](procedures/02-instrument-does-not-answer.md) | `NO_CONNECTION`, `TIMEOUT`, `MODBUS_ERROR`, `NO_DATA` |
| [Readings are invalid](procedures/03-invalid-readings.md) | `SENSOR_FAULT`, `OUT_OF_RANGE`, `STALE`, `SPIKE`, `DISAGREEMENT`, `WRONG_DEVICE` |
| [Gateway problems](procedures/04-gateway.md) | `GATEWAY_DOWN`, `CLOCK_WRONG` |
| [Broker, database or monitor](procedures/05-server-side.md) | `BROKER_DOWN`, empty dashboard, silent monitor |
| [Add, remove or swap an instrument](procedures/06-equipment-changes.md) | planned changes |
| [Backup and restore](procedures/07-backup-and-restore.md) | before risky changes, and after a loss |

## Four habits

1. **Look before you touch.** Write down what you see first. A restart can delete the evidence.
2. **Work from the outside in.** If three instruments fail together, look at what they share.
3. **Change one thing at a time**, then check again.
4. **Finish on paper.** The job is done when cause and action are written down.

On Windows, type `.\lab.cmd` instead of `./lab`. Everything else is the same.

Worked examples: [incident reports](incident-reports/README.md)
