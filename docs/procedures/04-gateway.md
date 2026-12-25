# Gateway problems

## `GATEWAY_DOWN`

All instruments behind one gateway go dark together. Do not visit the instruments yet.

1. `docker compose ps gateway-b` : is it running?
2. `docker compose logs --tail 20 gateway-b` : what was its last sentence?
3. Start it again: `docker compose up -d gateway-b`
4. `./lab status` : heartbeat below 10 seconds, instruments back to `good`.
5. `./lab report --minutes 30` : how many readings are missing? A dead gateway cannot collect
   anything, so this gap is real and belongs in the incident.

On a real gateway you would check the power supply, the link lights of both network ports, the IP
settings and the log before you restart it.

## `CLOCK_WRONG`

The values may be fine, but their times are not, so they get the flag `bad_time`.

1. Compare the clocks: `date -u` on Linux, `Get-Date -AsUTC` in PowerShell 7.
2. Check time synchronisation: `timedatectl status` on Linux, `w32tm /query /status` on Windows.
3. In this simulation: `./lab fault gateway-b off`.
4. Write the wrong time window into the incident. Never correct stored timestamps silently.
