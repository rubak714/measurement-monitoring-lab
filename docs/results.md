# Results

<!-- Written by scripts/drill.py. Do not edit the numbers by hand. -->

These numbers come from 3 rounds of `scripts/drill.py` against the running lab.
Everything is simulated. The faults and the rules were written together, so finding all
of them shows that the system works as designed. It is no promise for a real laboratory.

| Question | Result |
|---|---|
| Faults and outages noticed | 33 of 33 |
| False alarms during the drill | 0 |
| Typical time until an incident opens (median) | 8 s |
| Slowest | 38 s |
| Bad readings grouped into incidents | 315 readings became 33 incidents |
| Broker outage: longest gap in the data | 2.0 s (one reading every 2 s is normal) |
| Broker outage: readings delivered late instead of lost | 213 |
| Database outage: longest gap in the data | 2.0 s (one reading every 2 s is normal) |

## Time until each problem was noticed

| Incident | Fastest | Median | Slowest |
|---|---|---|---|
| `BROKER_DOWN broker` | 1 s | 1 s | 2 s |
| `GATEWAY_DOWN gateway-b` | 1 s | 2 s | 2 s |
| `CLOCK_WRONG gateway-b` | 5 s | 6 s | 8 s |
| `SENSOR_FAULT HUM-01` | 6 s | 8 s | 8 s |
| `TIMEOUT TEMP-02` | 6 s | 8 s | 8 s |
| `WRONG_DEVICE HUM-01` | 8 s | 8 s | 8 s |
| `OUT_OF_RANGE PRES-01` | 8 s | 8 s | 8 s |
| `NO_CONNECTION CURR-01` | 8 s | 8 s | 8 s |
| `STALE VOLT-01` | 10 s | 10 s | 10 s |
| `SPIKE CURR-01` | 15 s | 16 s | 38 s |
| `DISAGREEMENT TEMP-01` | 19 s | 19 s | 21 s |

## Run it yourself

```bash
python scripts/drill.py --rounds 3 --write docs/results.md
```
