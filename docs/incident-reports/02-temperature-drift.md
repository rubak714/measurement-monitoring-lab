# Incident: two thermometers disagree

| | |
|---|---|
| Number, code and subject | 112, `DISAGREEMENT`, TEMP-01 |
| Opened, cleared (UTC) | 25 December 2026, 11:58:41 to 11:58:53 |
| Handled by | Claude, in a drill |
| Instruments affected | TEMP-01, compared with TEMP-02 (simulated) |

## What was seen

Both thermometers sit on the same shelf of the climate chamber. Their difference had grown:

| Time | TEMP-01 minus TEMP-02 | Flag |
|---|---|---|
| 11:58:23 | +0.04 °C | good |
| 11:58:33 | +0.98 °C | good |
| 11:58:41, incident opens | +1.91 °C | good |
| 11:58:51 | +2.81 °C | good |

## What was checked, in this order

1. The whole path with `./lab check TEMP-01`: every step ok. The system works, the value is wrong.
2. Both curves: TEMP-02 continued its slow, normal movement. TEMP-01 left it.

The comparison alone does not prove which thermometer is wrong. With real devices, a third and
independent reference would decide.

## Cause

Drift of TEMP-01. In this drill the fault `drift` was switched on. It is much faster than real
drift, which usually takes months.

## Action

TEMP-01 taken out of service, fault removed, compared with TEMP-02 again, back in service.

## Which data is affected?

14 readings from 11:58:25 to 11:58:51. **All of them carry the flag `good`**, because each single
value was believable. The first ones were stored 16 seconds before the alarm.

## How do we know that it is fixed?

After the repair the difference stayed between -0.02 and +0.05 °C.

## What would help next time?

When a comparison fails, a person has to look back and mark the time window. The lab does not
change old flags by itself.
