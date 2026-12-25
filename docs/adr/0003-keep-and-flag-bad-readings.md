# 0003: Bad readings are flagged and kept

**Status:** decided by Claude during development, 25 December 2026. Not yet reviewed by Rubaiya.

**Problem:** what should happen with a value that is impossible, old, or from the wrong device?

**Alternatives**

1. Throw it away. The table stays clean, and nobody can explain the hole later.
2. Correct it, for example with the average of its neighbours. That invents data.
3. Store it with a flag that says why it must not be used.

**Decision:** number 3. Only the flag `good` may be used for results.

**Good:** the history of a fault stays visible, and the dashboard can count bad readings by reason.

**Bad:** everybody who queries the table must filter by flag. And a flag is only as good as its rule:
during slow drift the first wrong readings still say `good`, see
[incident 2](../incident-reports/02-temperature-drift.md).

A message that is not even well formed is different. It has no trustworthy time or instrument, so it
is refused and written to the log.
