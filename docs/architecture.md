# How the lab is built

## The path of one reading

```mermaid
flowchart LR
  subgraph field["field network"]
    I["6 simulated instruments"]
  end
  subgraph both["stands in both networks"]
    GA["gateway-a"]
    GB["gateway-b"]
  end
  subgraph it["IT network"]
    B["MQTT broker<br/>Mosquitto"]
    M["monitor<br/>rules and incidents"]
    D[("PostgreSQL")]
    G["Grafana"]
  end
  I -- "Modbus TCP" --> GA & GB
  GA & GB -- "MQTT" --> B --> M -- "SQL" --> D --> G
```

1. An **instrument** holds its value, a status word, a sample counter and its serial number
   in six Modbus registers.
2. A **gateway** asks every instrument every 2 seconds. It adds a timestamp and publishes the
   reading over MQTT.
3. The **broker** passes messages on. It knows who may write what: `gateway-a` can only write
   below `lab/gateway-a/`.
4. The **monitor** gives every reading a flag, stores it, and looks for the most likely cause
   when something is wrong.
5. **PostgreSQL** keeps readings, incidents and the equipment register. **Grafana** may only
   read.

The `laptop` service is the technician. It can plug into both networks, and the `lab` command
runs there.

## The register map of an instrument

| Register | Content | Why it is there |
|---|---|---|
| 0 and 1 | value, 32 bit float | the measurement |
| 2 | status word, 0 is healthy | the instrument can report its own sensor fault |
| 3 | sample counter | shows the difference between a steady value and a frozen instrument |
| 4 and 5 | serial number | shows whether the right instrument is connected |

`./lab frames TEMP-01` shows the raw bytes of one question and one answer, with a short
explanation of every field.

## Decisions, and the reason for each

**Two networks.** Instruments often cannot protect themselves, so office computers should not
reach them. Only the gateways stand in both networks.

**Bad readings are flagged and kept.** Deleting them would hide the problem and make it
impossible to say later why data is missing.

**Three in a row.** One failed poll is noted. Three equal failures in a row open an incident.
This costs a few seconds and avoids alarms about single hiccups.

**One cause, one incident.** When a gateway dies, its three instruments are only victims. The
monitor looks from the outside in: broker, gateway, instrument, value.

**The gateway waits, it does not forget.** While the broker is away, readings stay in the memory
of the gateway and arrive later, marked as `buffered`. A gateway that is itself switched off
loses its memory, and that gap stays visible in the data.

**A person closes incidents.** The monitor sees when a problem is gone. Only a person can write
down the cause and the action, so the incident stays open on paper until somebody does.

## Known limits

- Drift is found only where two instruments measure the same thing. Here that is TEMP-01.
  For the other four quantities, slow drift would stay invisible until the next calibration.
- The comparison says that two thermometers disagree. It cannot say which one is wrong.
- After a restart, the monitor waits 15 seconds before it judges anything.
- MQTT is not encrypted here. A real installation would use TLS.
- If the monitor is dead, no incident can open. `lab status` and one Grafana tile show when it
  was last seen, but nothing sends a message to a phone.
