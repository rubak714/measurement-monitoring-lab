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
| Slowest | 31 s |
| Bad readings grouped into incidents | 276 readings became 36 incidents |
| Broker outage: longest gap in the data | 2.0 s (one reading every 2 s is normal) |
| Broker outage: readings delivered late instead of lost | 216 |
| Database outage: longest gap in the data | 2.0 s (one reading every 2 s is normal) |
| Broker, gateway and monitor together: longest gap in the data | 2.0 s (one reading every 2 s is normal) |
| Broker, gateway and monitor together: readings delivered late instead of lost | 183 |

## Time until each problem was noticed

| Incident | Fastest | Median | Slowest |
|---|---|---|---|
| `GATEWAY_DOWN gateway-b` | 1 s | 1 s | 1 s |
| `BROKER_DOWN broker` | 1 s | 1 s | 2 s |
| `OUT_OF_RANGE PRES-01` | 6 s | 7 s | 8 s |
| `CLOCK_WRONG gateway-b` | 6 s | 7 s | 7 s |
| `WRONG_DEVICE HUM-01` | 7 s | 7 s | 8 s |
| `TIMEOUT TEMP-02` | 7 s | 8 s | 9 s |
| `SENSOR_FAULT HUM-01` | 7 s | 8 s | 9 s |
| `NO_CONNECTION CURR-01` | 8 s | 9 s | 9 s |
| `STALE VOLT-01` | 9 s | 9 s | 11 s |
| `SPIKE CURR-01` | 9 s | 14 s | 31 s |
| `DISAGREEMENT TEMP-01` | 16 s | 16 s | 17 s |

## Run it yourself

```bash
python scripts/drill.py --rounds 3 --write docs/results.md
```
