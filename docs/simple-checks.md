# Is a simple check enough?

<!-- Written by experiments/simple_checks.py. Do not edit the numbers by hand. -->

The first idea is always: test the connection, look at the value, done. So every fault ran
for 5 invented minutes past three simple checks, and past the rules of this lab.

| Fault | Port test | Is there a value? | Is the value in range? | This lab |
|---|---|---|---|---|
| `offline`, the instrument refuses connections, like a unit without power on its interface | after 0 s | after 0 s | after 0 s | after 4 s |
| `timeout`, the instrument accepts the connection but never answers | not noticed | after 0 s | after 0 s | after 4 s |
| `sensor_open`, the instrument answers and reports a broken sensor circuit | not noticed | after 0 s | after 0 s | after 4 s |
| `out_of_range`, the value is outside the measuring range | not noticed | not noticed | after 0 s | after 4 s |
| `stale`, the instrument repeats its last value and its sample counter stops | not noticed | not noticed | not noticed | after 6 s |
| `spike`, single values jump far away and come back | not noticed | not noticed | not noticed | after 22 s |
| `drift`, the value slowly moves away from the truth | not noticed | not noticed | not noticed | after 14 s |
| `wrong_device`, a different instrument answers at this address | not noticed | not noticed | not noticed | after 4 s |
| `drift` of the voltage, which nothing else measures | not noticed | not noticed | not noticed | not noticed |
| **Noticed, of the first 8 rows** | **1** | **3** | **4** | **8** |

"After 0 s" means with the first reading. The lab is slower there on purpose: it waits for
three bad readings in a row, so that one lost answer does not wake anybody up.

## What I take from it

- A port test only proves that somebody opens the door.
- The faults that a simple check misses are the ones that still show a normal number.
- They are found with something the value itself does not contain: a serial number, a sample
  counter, the readings before it, or a second instrument.
- The last row is a real gap in this lab. The voltage is measured only once, so its drift is not
  noticed here. A better limit does not help. A second instrument or a calibration does.

The faults and the rules were written together, so the last column is no promise for a real
laboratory.

```bash
python experiments/simple_checks.py
```
