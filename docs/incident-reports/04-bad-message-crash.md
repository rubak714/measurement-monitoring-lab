# Incident: one bad message stops the monitor

This one is different from the other reports. It is a **real defect in the AI-written code**, found
in a review and not planned as a drill.

| | |
|---|---|
| Found | 25 December 2026, 12:11 UTC, by testing a suspicion from a code review |
| Handled by | Claude |
| Services affected | monitor, and separately the gateways |

## Expected and observed

Expected: a broken message is skipped, and the monitor goes on. The code even had a line for that.

Observed: five broken messages were sent to the running lab. Four of them crashed the monitor, and
Docker restarted it four times.

| Message | Before | After |
|---|---|---|
| time is `"yesterday"` | crash | skipped |
| time is missing | crash | skipped |
| time is `1e300` | crash | skipped |
| value is `"hot"` | skipped | skipped |
| error is an object instead of a name | crash | skipped |

## Investigation

```bash
docker compose logs --since 40s monitor
docker inspect measurement-lab-monitor-1 --format '{{.RestartCount}}'
```

```
psycopg.errors.InvalidTextRepresentation: invalid input syntax for type double precision: "yesterday"
psycopg.errors.NotNullViolation: null value in column "measured_at" ...
psycopg.errors.DatetimeFieldOverflow: timestamp out of range: "1e+300"
psycopg.ProgrammingError: cannot adapt type 'dict' ...
```

## Root cause

The monitor caught mistakes that Python itself reports. A strange timestamp passed Python without a
problem and failed later, inside the database, with a different kind of error that nobody expected.

**Also considered:** catching every database error in the same place. That would hide real database
problems, for example a full disk, behind the words "skipped a broken message".

## The same mistake in a second place

The gateway trusted instruments in the same way. An answer with 2 registers instead of 6 stopped the
whole gateway, and with it all three instruments behind it.

## Action

- Every message is checked in one place before anybody uses it:
  [`messages.py`](../../src/measurelab/messages.py).
- The gateway reports a short answer as `modbus_error` and continues its round.

## How do we know that it is fixed?

The same five messages again: five lines "skipped a broken message", no restart. New automatic tests
cover them, and the gateway test fails when the fix is removed.

## Lesson

Data from another machine is a claim, not a fact. Check it at the door, not in the middle of the
house. And a line of code that handles errors is only a promise until somebody has triggered it.
