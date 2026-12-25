# Broker, database or monitor

| What you see | Most likely | First command |
|---|---|---|
| `BROKER_DOWN` | the MQTT broker stopped | `docker compose ps broker` |
| `lab` says that the database does not answer | PostgreSQL stopped | `docker compose ps db` |
| `lab status` warns that the monitor is silent | the monitor stopped | `docker compose ps monitor` |
| Grafana is empty, `lab status` is fine | Grafana or its database password | `docker compose logs --tail 20 grafana` |

## Repair

1. Read the last lines of the log: `docker compose logs --tail 30 broker`
2. Is the disk full? `df -h` on Linux, `Get-PSDrive C` on Windows.
3. Start the service again: `docker compose up -d broker`
4. If a login fails, compare the passwords in `.env`. The database reads its passwords only on
   the very first start, so changing `.env` later is not enough.

## What happens to the data?

- **Broker away:** the gateways keep readings in memory and deliver them later.
- **Database away:** the monitor keeps the messages in memory and waits.
- **Monitor away:** the broker keeps up to 20 000 messages for it.

`./lab report` counts the readings that a gateway delivered late.
