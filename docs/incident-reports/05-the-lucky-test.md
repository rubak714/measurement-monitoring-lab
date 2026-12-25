# Incident: the test that passed by luck

A **real defect** in this project, and the most instructive one so far. The lab said "no readings
lost". That was true only because the right service was always the fastest.

| | |
|---|---|
| Found | 25 December 2026, 12:43 UTC, by the automatic drill on GitHub |
| Who noticed | I saw that something had failed and asked for the reason. Claude investigated |
| Affected | version 0.2.0 and earlier: readings taken while the broker was away |

## Expected and observed

Expected: the broker is away for 20 seconds, the gateways keep their readings and deliver them later.

Observed on GitHub:

```
54 readings stored, 0 of them delivered late, longest gap 2.0 s
FAIL  The broker dies
```

The same test had passed in ten earlier rounds.

## Investigation

1. **What had changed?** Only a few badges in the README. So the change was not the cause, and the
   test had to depend on something random.
2. **Zero late readings, not a few.** So it was not a slow network. The whole bag was gone.
3. **Who comes back first?** The gateways reconnect within 1 to 4 seconds, and so does the monitor.
   The order is random.
4. **Suspicion:** the broker restarts without its memory. It no longer knows that the monitor wants
   these readings. If a gateway delivers now, the broker says "received" and throws the reading away.

To test the suspicion, the monitor was frozen on purpose, so that it came back last:

| Setup | Hole in the data | Late readings |
|---|---|---|
| broker had saved its memory to disk earlier | none | all arrived |
| broker had not saved its memory yet | **22 seconds** | **0** |
| the same after the fix | none | all arrived |

The first line was a trap. It looked as if the suspicion was wrong.

## Root cause

A receipt from the broker means "I took the letter". The gateway understood it as "the letter was
read". Between these two sentences, readings disappeared.

## A second defect: the test could not see the hole

The drill reported "longest gap 2.0 s" although 20 seconds were missing. It started looking exactly when
the broker died, so there was no earlier reading to measure the gap from. Only the count of late
readings gave it away.

## A third one, found on the same day

An experiment stopped the broker **and** restarted a gateway. The bag was only in memory, so a 17 second
hole appeared for its three instruments.

## Action

- Every reading goes into a small file on the gateway first: [`outbox.py`](../../src/measurelab/outbox.py).
- The gateway deletes it only when the **monitor** says that it is stored in the database. Without this
  answer, it sends the reading again after 10 seconds.
- The monitor recognises a reading that arrives twice.
- The drill now looks from 6 seconds before the outage, and has a new worst case: the broker forgets
  everything, a gateway restarts, and the monitor comes back last.

## Lessons

- A test that passes ten times can still depend on luck. Make the unlucky order happen on purpose.
- Only the last one in the chain can confirm that something has arrived.
- When a test says that all is well, check that it is able to say the opposite.
