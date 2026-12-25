# 0004: One cause opens one incident

**Status:** decided by Claude during development, 25 December 2026. I have not reviewed
it yet.

**Problem:** when a gateway dies, three instruments go silent. Four alarms send people to the wrong
place first.

**Alternatives**

1. One alarm for each symptom, and people work out the connection.
2. Grouping by time: everything that fails together belongs together. Two independent faults at the
   same moment would be mixed up.
3. Use what is known about the structure: which instrument is behind which gateway.

**Decision:** number 3. The rules look at broker, gateway, instrument and value in this order, and stop
at the first broken level.

**Good:** in the drill, five independent faults at the same moment give five incidents, and a dead
gateway gives one.

**Bad:** a second fault behind a dead gateway stays invisible until the gateway is back. The register
must know the correct gateway of every instrument.

Three equal failures in a row are needed for an incident. That costs a few seconds and avoids alarms
about a single lost answer.
