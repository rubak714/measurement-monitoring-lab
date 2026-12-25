# Measurement Monitoring Lab

**Can I trust the number on the screen?** This small laboratory creates typical faults in
measurement systems, finds the most likely cause, and leads a person through the repair.
Six simulated instruments, two gateways, MQTT, SQL and Grafana, on one computer and for 0 €.

[![CI](https://github.com/rubak714/measurement-monitoring-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/rubak714/measurement-monitoring-lab/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)
![Docker Compose](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)
![MQTT with Mosquitto](https://img.shields.io/badge/MQTT-mosquitto-6D28D9?logo=eclipsemosquitto&logoColor=white)
![Modbus TCP](https://img.shields.io/badge/modbus-TCP-D97706)
![PostgreSQL 17](https://img.shields.io/badge/postgresql-17-4169E1?logo=postgresql&logoColor=white)
![Grafana 13](https://img.shields.io/badge/grafana-13-F46800?logo=grafana&logoColor=white)
![More than 90 tests pass](https://img.shields.io/badge/tests-90%2B%20passing-0aac23)
![Simulated data](https://img.shields.io/badge/data-simulated-BE185D)
[![License: MIT](https://img.shields.io/badge/license-MIT-0F766E)](LICENSE)

![Dashboard of the running lab after several fault drills](docs/screenshots/dashboard.png)

> [!IMPORTANT]
> **Everything here is simulated.** There are no real instruments, no real calibrations and no
> accredited laboratory behind this project. An AI assistant wrote most of it, and I say
> [exactly which parts](docs/AI_ASSISTANCE.md).

⏱️ **In a hurry?** Look at the [results](#-results), one [incident report](docs/incident-reports/02-temperature-drift.md)
and the [troubleshooting tree](docs/TROUBLESHOOTING.md).

| 🔎 Understand | 🛠️ Use | ✅ Check |
|---|---|---|
| [The problem](#-the-problem) | [Start it](#-start-it) | [Results](#-results) |
| [How it works](#-how-it-works) | [Break something](#-break-something) | [Tests](#-tests) |
| [Decisions](#-decisions-and-their-price) | [Troubleshooting](docs/TROUBLESHOOTING.md) | [Security](#-security) |
| [Engineering Footprints](#-rubaiyas-engineering-footprints) | [Play detective](#-play-detective) | [What went wrong](#-what-went-wrong-on-the-way) |
| [Real work](#-what-it-has-to-do-with-real-work) | [Backup](docs/procedures/07-backup-and-restore.md) | [Limits](#-limits-and-next-steps) |

## 🧭 The problem

I chose this topic because it connects IT infrastructure with measurement technology. The problem behind
it is simple: a wrong measurement often looks right:

- A **frozen** thermometer keeps showing its last value. It is like a stopped clock, which still shows
  a time.
- After a **swap**, a different instrument answers, and nobody has updated the register.
- **Drift** moves a value so slowly that no limit is ever crossed.
- Three instruments look broken, and in truth **one gateway** has lost its power.

In a laboratory, decisions are based on these numbers. So the IT behind the instruments has to answer
three questions: did the reading arrive, can it be trusted, and what is broken if not?

**Goals:** create these faults on purpose, name the most likely cause, never lose or hide data
silently, and end every incident with a written cause and action.

**Not a goal:** controlling machines, replacing calibration, or running in production.

## 🧩 How it works

![Block diagram: six instruments, two gateways, broker, monitor, PostgreSQL and Grafana, and the six questions the monitor asks about every reading](docs/diagrams/how-it-works.svg)

| Part | Job |
|---|---|
| Instruments | speak real Modbus TCP and can play eight different faults |
| Gateways | read them every 2 seconds, and keep each one until it is safely stored |
| Monitor | refuses broken messages, flags every reading, names the cause, opens and clears incidents |
| Equipment register | serial number, range, location, calibration date, history, in or out of service |
| `lab` command | the technician's tool for checks, incidents, records and reports |

Network plan, message sequence and the life of an incident: [architecture](docs/ARCHITECTURE.md)

## 🚀 Start it

I chose [Docker](https://docs.docker.com/get-started/get-docker/) with Compose, so that the whole lab starts
with one command. It was tested on Linux. Windows and macOS should work the same way with Docker Desktop, but I have not tried that yet.

```bash
git clone https://github.com/rubak714/measurement-monitoring-lab
cd measurement-monitoring-lab
cp .env.example .env                    # Windows: copy .env.example .env
docker compose up -d --build --wait
./lab status                            # Windows: .\lab.cmd status
```

The dashboard is at <http://localhost:3000>. I keep it reachable only from the same computer.

## 💥 Break something

```bash
./lab fault VOLT-01 stale     # the instrument freezes, its value still looks healthy
./lab status                  # after about 10 seconds there is an incident
./lab check VOLT-01           # walk from the cable to the database, stop at the first broken step
./lab frames VOLT-01          # the raw Modbus bytes, explained
./lab fault VOLT-01 off       # the repair
./lab close 1 --by "me" --cause "frozen interface" --action "restarted, counter moves again"
```

This is what the check prints for the frozen instrument:

```
1. name      ok    instruments is 172.18.0.2
2. port      ok    TCP port 5025 on instruments
3. protocol  ok    the instrument answers
4. identity  ok    serial 440001, register says 440001
5. value     ok    value 11.9813 V, status word 0
6. fresh     FAIL  sample counter 23349, then 23349

The first broken step is 'fresh'. Start there.
```

`./lab fault list` shows all faults. A real service can be stopped too, for example with
`docker compose kill gateway-b`.

## 🕵️ Play detective

One instrument, one hidden fault, five clues. No Docker needed:

```bash
pip install -r requirements.txt
python scripts/mystery.py
```

```
Somebody calls: "HUM-01 looks strange. Can you have a look?"

  1  Test the port
  2  Read one value
  3  Read eight values, one per second
  4  Look at the raw registers, twice
  5  Open the equipment register
  g  I know what it is
```

Be careful: sometimes the instrument is healthy.

## 📊 Results

<!-- results:start -->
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
<!-- results:end -->

The drill script writes these numbers, nobody types them. The faults and the rules were written
together, so the table shows that the system works as designed. It is no promise for a real
laboratory. Details: [results of the drill](docs/results.md)

## 🧪 Tests

| Level | What it checks | Command |
|---|---|---|
| Unit | rules, broken messages, real Modbus traffic, waiting readings, uncertainty by hand, links in the documents | `pytest` |
| Security | logins, access rules, network separation | `python scripts/security_check.py` |
| Recovery | a backup can really be restored | `python scripts/backup.py save` |
| Whole system | every fault, five kinds of outage, false alarms, lost readings | `python scripts/drill.py` |

GitHub runs all of them on every push to `main`. What passed, and what could not be tested:
[test results](docs/TEST_RESULTS.md)

## 👣 Rubaiya's Engineering Footprints

The path to this lab, with its wrong turns. The [whole page](docs/FOOTPRINTS.md) takes five minutes.

| | |
|---|---|
| 🌱 **Curiosity Before Code** | Is it enough to look at the value? [No. Four of eight faults still show a normal number.](docs/simple-checks.md) |
| 🏛️ **The Failure Museum** | Six real defects that all looked fine, from the lucky test to the blind ruler |
| 🌩️ **What If Everything Breaks?** | Broker, gateway and monitor fail together. The longest hole went from 22 seconds to none |
| 💬 **Claude Suggested. Rubaiya Questioned** | Five moments where a question changed the project |
| 🏢 **If This Were My Company's Infrastructure** | Six steps before this could be trusted, in order |

## 🧠 Decisions and their price

| Decision | Why | The price |
|---|---|---|
| [Instruments speak real Modbus](docs/adr/0002-real-modbus-traffic.md) | closed ports and silence are real, so there is something to diagnose | a small server of its own |
| [Keep bad readings, with a flag](docs/adr/0003-keep-and-flag-bad-readings.md) | a hole in the data can be explained later | every query must look at the flag |
| [One cause, one incident](docs/adr/0004-one-cause-one-incident.md) | nobody visits three healthy instruments because of one dead gateway | a second fault behind it stays hidden for a while |
| [Keep a reading until the monitor has it](docs/adr/0007-receipt-from-the-reader.md) | the broker can lose what it has accepted | one more message for each reading |
| [Two networks](docs/adr/0006-separate-networks.md) | Modbus has no password | the laptop is a bridge between them |

The reasons for MQTT, PostgreSQL, Grafana and Docker Compose, and the alternatives:
[technical decisions](docs/TECHNICAL_DECISIONS.md)

## 🐞 What went wrong on the way

These are real defects that were found and fixed in this project:

| Defect | How it was found | What changed |
|---|---|---|
| Readings vanished when the broker came back before the monitor | the drill failed on GitHub after ten lucky rounds | a [receipt from the monitor](docs/incident-reports/05-the-lucky-test.md), not from the broker |
| One message with a broken timestamp stopped the monitor | sending bad messages on purpose | every message is [checked at the door](docs/incident-reports/04-bad-message-crash.md) |
| `lab check` passed a frozen instrument as healthy | a drill | a new step reads the sample counter twice |
| `lab status` showed an old value with the flag `good` while its gateway was down | a drill | values older than 15 seconds are shown as `OLD VALUE` |
| Every restart of the monitor blamed the broker | reading the log after a restore | no judgement in the first 15 seconds |
| The dashboard drew a line across missing data | looking at the picture | gaps are shown as gaps |

## 🔒 Security

Separate accounts for every sender and reader, separate networks for instruments and servers, no
service open to the outside, no passwords in the repository. MQTT is not encrypted, so this lab
belongs on one computer. More: [security notes](SECURITY.md)

## 🏭 What it has to do with real work

| In this lab | In a laboratory or company |
|---|---|
| Walk from the name to the port to the protocol to the value | first steps for any device that "does not work" |
| Equipment register, out of service, history | equipment management |
| Incident with cause and action | ticket and corrective action |
| Compare two thermometers | intermediate checks between calibrations |
| Backup that has been restored once | IT operations |

📚 Two pages for the background: [measurement basics](docs/measurement-basics.md) and
[ideas borrowed from accredited laboratories](docs/accredited-lab-ideas.md)

## 🚧 Limits and next steps

The most important limits: drift is only found where two instruments measure the same thing, nothing
sends a message to a phone, and MQTT is not encrypted. The [full list](docs/LIMITATIONS.md) also says
what real use would need. The [next idea](docs/next-ideas.md) is one real sensor.

## 🙋 Who made this

I am Rubaiya. I chose the topic, the technologies and the limits. Claude, an AI assistant,
designed and wrote the code, the tests and the first version of the documents. What I have personally
run and reviewed is recorded in my [learning journal](docs/LEARNING_JOURNAL.md) and in
[AI assistance](docs/AI_ASSISTANCE.md).

<details>
<summary>📁 Folders in this repository</summary>

```
src/measurelab/     instruments, gateway, rules, monitor, lab command
infrastructure/     settings for Mosquitto, PostgreSQL and Grafana
config/             the equipment register
scripts/            fault drill, security check, backup, detective game
experiments/        questions that were tested, with their results
tests/              automatic tests
docs/               architecture, decisions, procedures, incident reports
```

</details>

<details>
<summary>📖 Sources</summary>

- [Modbus specifications](https://www.modbus.org/)
- [MQTT 3.1.1 standard](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html)
- [Mosquitto configuration](https://mosquitto.org/man/mosquitto-conf-5.html)
- [pymodbus](https://pymodbus.readthedocs.io/) and [Eclipse Paho](https://eclipse.dev/paho/)
- [PostgreSQL backup](https://www.postgresql.org/docs/17/backup-dump.html)
- [Guide to the expression of uncertainty in measurement](https://www.bipm.org/en/publications/guides)

</details>

[MIT License](LICENSE)
