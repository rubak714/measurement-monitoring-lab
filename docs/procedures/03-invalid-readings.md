# Readings are invalid

**Codes:** `SENSOR_FAULT`, `OUT_OF_RANGE`, `STALE`, `SPIKE`, `DISAGREEMENT`, `WRONG_DEVICE`

The connection works, so do not start with the network. The question is: can I trust the number?

| Code | First check | Then |
|---|---|---|
| `SENSOR_FAULT` | sensor cable and connector | sensor resistance, or a spare sensor |
| `OUT_OF_RANGE` | unit and scaling, for example °C against °F | the sensor, then the process itself |
| `STALE` | `./lab frames ID` twice: does the sample counter move? | restart the instrument, watch the counter |
| `SPIKE` | does it happen when another machine switches on? | loose contact, shielding, grounding |
| `DISAGREEMENT` | do both sensors sit in the same place? | compare both with a third reference |
| `WRONG_DEVICE` | `./lab register ID` against the label on the device | correct the cable, the address or the register |

## Decide about the data

1. When did it start? For `DISAGREEMENT` the drift began **before** the alarm. Look at the curve
   and find the last moment when both lines agreed.
2. Readings that already have a bad flag are excluded. Readings from the start of a drift still
   have the flag `good`. Write the time window into the equipment log.
3. Tell the people who used the values.

## If you cannot repair it now

```bash
./lab service TEMP-01 out --by "your name" --reason "drift, waits for comparison"
```

The instrument stays in the register and opens no new incidents. When it comes back, use
`service TEMP-01 in` with the reason.

## Prove it

Ten good readings in a row, and for a thermometer pair, two lines that agree again. Then close
the incident with cause and action.
