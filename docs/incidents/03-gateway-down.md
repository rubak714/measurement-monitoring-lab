# Incident: three instruments go dark

| | |
|---|---|
| Number, code and subject | 111, `GATEWAY_DOWN`, gateway-b |
| Opened, cleared (UTC) | 25 December 2026, 11:58:23 to 11:58:55 |
| Handled by | Claude, in a drill |
| Instruments affected | PRES-01, VOLT-01, CURR-01 (simulated) |

## What was seen

Three instruments stopped sending at the same moment. The monitor opened one incident for the
gateway and none for the instruments.

## What was checked, in this order

1. What do the three share? The same gateway.
2. `./lab check PRES-01`: the instrument itself answered with 1005.36 hPa and the right serial
   number. The first broken step was `gateway`, with a heartbeat 29 seconds old.

So nobody had to visit three healthy instruments.

## Cause

The gateway process was stopped. In this drill it was killed with `docker compose kill gateway-b`.

## Action

`docker compose up -d gateway-b`

## Which data is affected?

A gap of 31 seconds for each of the three instruments, from 11:58:21 to 11:58:52. With one reading
every 2 seconds, about 15 readings per instrument were never taken. They cannot be recovered.

## How do we know that it is fixed?

The heartbeat was back, and all three instruments delivered readings with the flag `good`.

## What would help next time?

The gateway keeps readings while the **broker** is away, but nothing measures while the gateway
**itself** is off. If this gap matters, a second gateway or a logger inside the instrument is needed.
