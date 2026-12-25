# Measurement Monitoring Lab

**A small, fully simulated measurement laboratory for practising fault finding: instruments,
gateways, MQTT, SQL and Grafana, on one computer and for 0 €.**

[![CI](https://github.com/rubak714/measurement-monitoring-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/measurement-monitoring-lab/actions/workflows/ci.yml)

![Dashboard of the simulated lab after a round of fault drills](docs/images/dashboard.png)

> **Everything here is simulated.** There are no real instruments, no real calibrations and no
> accredited laboratory behind this project. It shows how I think about measurement data, IT
> systems and faults. It does not replace hands-on experience with real devices.

## Hi, I am Rubaiya

I like systems that tell the truth. A number on a screen looks trustworthy. But is it?

- The thermometer may have **frozen** an hour ago and keep repeating its last value.
- Somebody may have **swapped** the instrument, and nobody updated the register.
- The value may **drift** so slowly that no limit is ever crossed.
- Three instruments may look broken when only **one gateway** has lost its power.

It is like a stopped clock on the wall. It still shows a time, and twice a day it is even right.

So I wanted a small lab that I can break as often as I like, without hurting anything. It creates
these faults on purpose, finds the most likely cause, and asks a person to write down what happened.

## Results

<!-- results:start -->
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
<!-- results:end -->

How the numbers were made, and what they do not prove: [docs/results.md](docs/results.md)

## Start it

You need [Docker](https://docs.docker.com/get-started/get-docker/) with Compose. It runs on Linux,
Windows and macOS.

```bash
git clone https://github.com/rubak714/measurement-monitoring-lab
cd measurement-monitoring-lab
cp .env.example .env          # Windows: copy .env.example .env
docker compose up -d --build
./lab status                  # Windows: lab status
```

The dashboard is at <http://localhost:3000>. It only listens on your own computer.

## Break something

```bash
./lab fault VOLT-01 stale     # the instrument freezes, its value still looks healthy
./lab status                  # after about 10 seconds there is an incident
./lab incident 1              # what does it mean, what do I check first?
./lab check VOLT-01           # walk from the cable to the database, step by step
./lab frames VOLT-01          # the raw Modbus bytes, explained
./lab fault VOLT-01 off       # the repair
./lab close 1 --by "me" --cause "frozen interface" --action "restarted, counter moves again"
```

`./lab fault list` shows all eight instrument faults and the gateway fault. You can also stop a
real service: `docker compose kill gateway-b`.

## How it works

```mermaid
flowchart LR
  I["6 instruments"] -- "Modbus TCP" --> G["2 gateways"] -- "MQTT" --> B["broker"]
  B --> M["monitor"] -- "SQL" --> D[("PostgreSQL")] --> F["Grafana"]
```

| Part | Job |
|---|---|
| Instruments | six simulated devices that speak real Modbus TCP |
| Gateways | read them every 2 seconds, and keep the readings while the broker is away |
| Monitor | gives each reading a flag, names the likely cause, opens and clears incidents |
| Equipment register | serial number, range, location, calibration date, history, in or out of service |
| `lab` command | the technician's tool for checks, incidents, records and reports |

More: [architecture and decisions](docs/architecture.md)

## Documents

- [Procedures](docs/procedures/README.md) for every type of fault, with Linux and Windows commands
- [Incident reports](docs/incidents/README.md) from the drills, and an empty form
- [Measurement basics](docs/measurement-basics.md): accuracy, calibration, uncertainty
- [Ideas borrowed from accredited laboratories](docs/accredited-lab-ideas.md)
- [My own runs](docs/proof.md) and [next ideas](docs/next-ideas.md)

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest                        # rules, Modbus traffic, register, uncertainty
python scripts/drill.py       # breaks the running lab and measures the reaction
```

## Who made this

Rubaiya chose the topic, the technologies and the limits. Claude, an AI assistant, designed and
wrote the code, the tests and the first version of all documents.
The details are in [how this was built](docs/how-this-was-built.md).

[MIT License](LICENSE)
