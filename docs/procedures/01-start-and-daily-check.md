# Start, stop and daily check

## Start

```bash
docker compose up -d --build
./lab status
```

Wait about 30 seconds. Expected: both gateways `online`, six instruments with the flag `good`,
and no active incidents.

## Daily check

1. `./lab status` : is everything online and fresh?
2. `./lab incidents` : does an old incident still need a written cause?
3. `./lab report --minutes 1440` : how complete was the last day?
4. `./lab register` : is a calibration overdue or due soon?
5. Look at both chamber thermometers in Grafana. The lines should lie on top of each other.

## Stop

```bash
docker compose down
```

This keeps all data. `docker compose down --volumes` deletes the database as well, and nobody
can undo that.
