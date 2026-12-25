# Architecture

Contents: [components](#components) · [networks](#networks-and-access) ·
[one reading](#the-path-of-one-reading) · [outages](#what-happens-during-an-outage) ·
[incidents](#the-life-of-an-incident) · [checks on GitHub](#checks-on-every-push)

All diagrams show what is really implemented.

## Components

```mermaid
flowchart LR
  I["instruments<br/>6 simulated devices"] -- "Modbus TCP<br/>every 2 s" --> G["gateway-a, gateway-b<br/>read, add time, buffer"]
  G -- "MQTT" --> B["broker<br/>Mosquitto"]
  B --> M["monitor<br/>check, judge, find the cause"]
  M -- "SQL" --> D[("db<br/>PostgreSQL")]
  D -- "read only" --> F["grafana"]
  L["laptop<br/>the lab command"] -.-> I
  L -.-> D
```

| Service | Job | Code or settings |
|---|---|---|
| `instruments` | answers Modbus questions, can play eight faults | [`instruments.py`](../src/measurelab/instruments.py) |
| `gateway-a`, `gateway-b` | read three instruments each, keep every reading until it is stored | [`gateway.py`](../src/measurelab/gateway.py), [`outbox.py`](../src/measurelab/outbox.py) |
| `broker` | passes messages on and checks who may write where | [`mosquitto/`](../infrastructure/mosquitto/acl) |
| `monitor` | refuses broken messages, flags readings, opens and clears incidents | [`messages.py`](../src/measurelab/messages.py), [`rules.py`](../src/measurelab/rules.py), [`monitor.py`](../src/measurelab/monitor.py) |
| `db` | readings, incidents, equipment register and its history | [`01-schema.sql`](../infrastructure/postgres/01-schema.sql) |
| `grafana` | dashboard | [`lab.json`](../infrastructure/grafana/dashboards/lab.json) |
| `laptop` | the place where the `lab` command runs | [`cli.py`](../src/measurelab/cli.py) |

## Networks and access

```mermaid
flowchart TB
  subgraph pc["your computer"]
    W["browser"]
    subgraph it["it network"]
      B["broker"]
      M["monitor"]
      D[("db")]
      F["grafana"]
    end
    subgraph both["connected to both networks"]
      G["gateway-a, gateway-b"]
      L["laptop"]
    end
    subgraph field["field network"]
      I["instruments"]
    end
  end
  W -- "127.0.0.1:3000" --> F
  G --- it
  G --- field
  L --- it
  L --- field
```

| Who | May do | May not do |
|---|---|---|
| `gateway-a` | write below `lab/gateway-a/`, read its own receipts | write as another gateway, read other topics |
| `monitor` on the broker | read below `lab/`, write receipts | write readings |
| `grafana_reader` in the database | read | change or delete |
| anybody without a password | | connect to the broker |

[`scripts/security_check.py`](../scripts/security_check.py) tries these forbidden things in the
running lab.

## The path of one reading

```mermaid
sequenceDiagram
  participant I as Instrument
  participant G as Gateway
  participant B as Broker
  participant M as Monitor
  participant D as Database
  G->>I: Read registers 0 to 5
  I-->>G: value, status, counter, serial number
  G->>G: write the reading into a file
  G->>B: JSON with the gateway time
  B->>M: the same message
  M->>M: Is the message well formed?
  M->>M: Which flag does the reading get?
  M->>D: store value, flag and both times
  M-->>G: receipt, through the broker
  G->>G: delete the copy
  Note over M,D: every 2 seconds the monitor also looks for problems
  M->>D: open or clear incidents
```

### The registers of an instrument

| Register | Content | Why it is there |
|---|---|---|
| 0 and 1 | value, 32 bit float | the measurement |
| 2 | status word, 0 is healthy | the instrument can report its own sensor fault |
| 3 | sample counter | shows the difference between a steady value and a frozen instrument |
| 4 and 5 | serial number | shows whether the right instrument is connected |

`./lab frames TEMP-01` prints the raw bytes of one question and one answer, and explains every
field.

## What happens during an outage

| What stops | Who keeps the data | What is lost |
|---|---|---|
| broker, monitor or database, alone or together | each gateway, up to 10 000 readings in a file | nothing for almost two hours, then the oldest first |
| gateway | its file survives a restart | only what was not measured in that time |

The gateway deletes a reading only after the monitor has stored it. Why the receipt of the broker is not
enough: [the test that passed by luck](incident-reports/05-the-lucky-test.md)

## The life of an incident

```mermaid
stateDiagram-v2
  [*] --> Active: three equal failures in a row
  Active --> Cleared: the monitor no longer sees the problem
  Cleared --> Closed: a person writes cause and action
  Closed --> [*]
```

Before the monitor opens an incident, it looks from the outside in: broker, gateway, instrument,
value. When something big is broken, the things behind it are victims and get no incident of their
own.

## Checks on every push

```mermaid
flowchart LR
  P["push"] --> T["style and unit tests<br/>Linux and Windows"]
  P --> V["known security problems<br/>in the Python packages"]
  P --> S["start the whole lab"] --> X["security checks"] --> K["backup and restore check"] --> R["fault drill"]
```

There is no automatic deployment. The lab runs on one computer.

Next: [technical decisions](TECHNICAL_DECISIONS.md) · [known limits](LIMITATIONS.md)
