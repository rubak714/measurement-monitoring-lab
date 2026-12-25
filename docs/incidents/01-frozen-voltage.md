# Incident: the value that looked perfect

| | |
|---|---|
| Number, code and subject | 114, `STALE`, VOLT-01 |
| Opened, cleared (UTC) | 25 December 2026, 12:00:41 to 12:01:00 |
| Handled by | Claude, in a drill |
| Instruments affected | VOLT-01 (simulated) |

## What was seen

The bench voltage showed 11.965 V. That is a normal value, inside the range, and the instrument
reported status 0, healthy. Only the flag `stale` said that something was wrong.

## What was checked, in this order

1. Name, port and protocol: all ok, so it was not the network.
2. Serial number: matched the register, so it was the right instrument.
3. Two raw Modbus answers, two seconds apart, with `./lab frames VOLT-01`:

   ```
   41 3f 71 b3  value, 32 bit float: 11.9653       41 3f 71 b3  value, 32 bit float: 11.9653
   5a e1        sample counter: 23265              5a e1        sample counter: 23265
   ```

   The counter should go up every second. It stood still.

## Cause

The instrument had stopped measuring and kept answering with its last value. In this drill the
fault `stale` was switched on.

## Action

Fault removed. On a real device this would be a restart of the instrument.

## Which data is affected?

11 readings from 12:00:36 to 12:00:56. All of them already had the flag `stale`, so none would be
used by mistake.

## How do we know that it is fixed?

New readings have the flag `good`, which is only possible when the counter moves again.

## What would help next time?

`lab check` did not look at the counter, so it passed the instrument and blamed the storage step.
After this drill it got a new step called `fresh`, which reads the counter twice.
