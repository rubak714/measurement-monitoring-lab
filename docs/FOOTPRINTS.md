# 👣 Rubaiya's Engineering Footprints

A finished project shows the answer. This page shows the way there: the questions, the wrong turns and
the arguments. Every claim links to a test, a report or a commit.

> [!NOTE]
> Where it says "I", it was my decision or my question. Claude, an AI assistant, ran the experiments and
> wrote this page from the records of the project. My own runs are in the
> [learning journal](LEARNING_JOURNAL.md).

| | |
|---|---|
| 🌱 [Curiosity Before Code](#-curiosity-before-code) | 🏛️ [The Failure Museum](#-the-failure-museum) |
| 🕵️ [My Inner Detective](#-my-inner-detective) | 🌩️ [What If Everything Breaks?](#-what-if-everything-breaks) |
| ⚖️ [Behind the Decisions](#-behind-the-decisions) | 💬 [Claude Suggested. Rubaiya Questioned](#-claude-suggested-rubaiya-questioned) |
| 🏢 [If This Were My Company's Infrastructure](#-if-this-were-my-companys-infrastructure) | 🎒 [Things I Wish I Knew Before Starting](#-things-i-wish-i-knew-before-starting) |

## 🌱 Curiosity Before Code

I asked for experiments instead of opinions. These four questions got one each.

| Question | Tempting answer | What the experiment said |
|---|---|---|
| Is it enough to test the connection and look at the value? | yes, what else is there? | [no: four of eight faults still show a normal number](simple-checks.md) |
| How far apart may two thermometers be? | as close as the noise allows | [0.1 °C would be quiet, but the data sheets allow 0.4 °C](experiments.md) |
| Why wait for three failures in a row? | faster is always better | [one in a row means 2 580 useless calls per day, three means less than one](experiments.md) |
| Does "received" mean that the reading has arrived? | of course | [no, and this answer was wrong for a whole version](incident-reports/05-the-lucky-test.md) |

The first one is the reason why this lab exists:

| | Port test | Is there a value? | Is it in range? | This lab |
|---|---|---|---|---|
| Faults noticed, of 8 | 1 | 3 | 4 | 8 |

The other four are the dangerous ones, because the screen looks fine. And one drift stays invisible even
for this lab: the voltage is measured only once, so nothing can contradict it.

## 🏛️ The Failure Museum

Real defects of this project. Nothing here was staged.

| Exhibit | What it looked like | What it really was | Found by |
|---|---|---|---|
| 🎲 **The lucky test** | ten green drills in a row | the right service was always the fastest | the first red drill on GitHub |
| 🙈 **The blind ruler** | "longest gap 2.0 s" while 20 seconds were missing | the drill began to measure after the hole had started | asking why two numbers disagreed |
| ✉️ **The poisoned letter** | a monitor that worked perfectly | one message with a broken timestamp stopped it | sending nonsense on purpose |
| 🧊 **The healthy frozen instrument** | eight green steps in `lab check` | nobody had asked whether the value was new | a drill |
| 👉 **The false accusation** | "the broker is down" | the monitor had just woken up and heard nothing yet | reading the log after a restore |
| 🌉 **The invented line** | a smooth curve on the dashboard | a gap, painted over | looking at the picture |

They have one thing in common: before each discovery, **everything looked fine**.

The full stories: [the lucky test](incident-reports/05-the-lucky-test.md) and
[the poisoned letter](incident-reports/04-bad-message-crash.md)

## 🕵️ My Inner Detective

Somebody says "the value looks strange". Where do I begin?

```mermaid
flowchart TD
  A[The value looks strange] --> B{Does the port open?}
  B -- no --> B1[offline]
  B -- yes --> C{Is there an answer?}
  C -- no --> C1[timeout]
  C -- yes --> D{Right serial number?}
  D -- no --> D1[wrong device]
  D -- yes --> E{Status word 0?}
  E -- no --> E1[sensor circuit open]
  E -- yes --> F{Does the counter move?}
  F -- no --> F1[frozen, an old value]
  F -- yes --> G{Value inside the range?}
  G -- no --> G1[out of range]
  G -- yes --> H{What do several values do?}
  H -- jump --> H1[spike]
  H -- walk away --> H2[drift]
  H -- stay calm --> H3[healthy, and that is a result too]
  classDef ask fill:#DBEAFE,stroke:#1D4ED8,color:#111827
  classDef bad fill:#FEE2E2,stroke:#B91C1C,color:#111827
  classDef good fill:#DCFCE7,stroke:#15803D,color:#111827
  class A,B,C,D,E,F,G,H ask
  class B1,C1,D1,E1,F1,G1,H1,H2 bad
  class H3 good
```

The order matters. The value comes late, because a number from the wrong instrument is not worth a
discussion.

**The game.** The computer hides one fault, or none at all. The player chooses the clues. It needs Python, but no
Docker:

```bash
pip install -r requirements.txt
python scripts/mystery.py
```

```
Somebody calls: "HUM-01 looks strange. Can you have a look?"

> The port is open.
> Status word 1, serial number 420001, sample counter 26621 and 1.5 seconds later 26622
```

Every game has a number. `python scripts/mystery.py --case 3` gives two people the same case, so they can
compare who needed fewer clues.

## 🌩️ What If Everything Breaks?

Losing one service is a friendly test. So the drill now creates the most unfriendly order: the broker
forgets everything, a gateway restarts in the middle, and the monitor wakes up last.

```mermaid
sequenceDiagram
  participant G as Gateway
  participant B as Broker
  participant M as Monitor
  rect rgb(254, 226, 226)
  Note over G,M: Before
  G->>B: here are 20 seconds of readings
  B-->>G: received
  Note over G: deletes its copy
  Note over B: knows no reader, throws them away
  M->>B: I am back, anything for me?
  B-->>M: no
  end
  rect rgb(220, 252, 231)
  Note over G,M: Now
  G->>B: here are 20 seconds of readings
  Note over G: keeps its copy in a file
  M->>B: I am back
  G->>B: here they are again
  B->>M: readings
  M-->>G: stored in the database
  Note over G: only now deletes its copy
  end
```

| Situation, forced on purpose | Longest hole before | Longest hole now |
|---|---|---|
| The broker forgets its readers, and the monitor comes back last | 22.0 s | 2.0 s |
| The broker is away, and a gateway restarts | 17.2 s | 2.0 s |

One reading every 2 seconds is normal, so 2.0 s means that nothing is missing.

**What still breaks it:** a gateway that is off measures nothing. After almost two hours without the
monitor its file is full, and the oldest readings go first. If the disk of the gateway dies, its waiting
readings die with it.

## ⚖️ Behind the Decisions

| The other way | The way it went | Because | What it costs |
|---|---|---|---|
| throw bad readings away | [keep them with a flag](adr/0003-keep-and-flag-bad-readings.md) | later somebody will ask what happened at 14:05 | every query must look at the flag |
| report every silent instrument | [report one cause](adr/0004-one-cause-one-incident.md) | nobody should visit three healthy instruments | a second fault behind it stays hidden for a while |
| trust the receipt of the broker | [wait for the reader](adr/0007-receipt-from-the-reader.md) | the middle of a chain cannot speak for its end | one more message for each reading |
| set the limit to 0.1 °C | [0.5 °C](experiments.md) | statistics did not know what the data sheet knows | small drifts stay unseen |

One decision was wrong and is still here to read: [0005](adr/0005-buffer-in-the-gateway.md) kept the
readings in memory. It lasted less than a day.

## 💬 Claude Suggested. Rubaiya Questioned

Claude wrote the code. These are the moments where my questions changed the project.

| What Claude had done | What I said | What changed |
|---|---|---|
| built a working lab | I asked whether its values have any impact | a drill in three rounds now measures them, and nobody types a number |
| written about my motivation | do not invent my motivation, ask me | the sentences were deleted |
| finished the first version | check the whole project again, and make a plan first | the check found the two crashes from broken messages |
| set 0.8 °C without a reason | I want experiments | the limit went on trial and is now 0.5 °C |
| pushed a change that only added badges | something failed, find out what | the lucky test, the most serious defect so far |

In the last row the change was harmless. Pressing "run again" would probably have given a green check,
and the defect would still be there.

What I have not reviewed yet is marked openly in [AI assistance](AI_ASSISTANCE.md).

## 🏢 If This Were My Company's Infrastructure

This lab would not be ready. This is the order in which it would have to grow up, and why.

| | Step | The risk it removes |
|---|---|---|
| 1 | Send serious incidents to a person | at night, the best alarm rings for nobody |
| 2 | Save the database every night to another machine, and restore it once a month | a backup that nobody has restored is only a hope |
| 3 | Encrypt MQTT and the database connection | passwords can be read on the network |
| 4 | Give every person an own login | today the names in the equipment log are typed in |
| 5 | Measure every critical quantity twice | today a drifting voltage is invisible |
| 6 | Decide how long an outage may last, and only then buy a second server | a second server without this number is a guess |

What I would **not** do: let the program correct a value by itself. It can say "do not trust this". A
person decides what is true. All the gaps: [known limits](LIMITATIONS.md)

## 🎒 Things I Wish I Knew Before Starting

What the project had to find out the hard way:

1. **A normal number is not a healthy instrument.** Half of the faults look perfect.
2. **"Received" is not "stored".** Ask the last one in the chain.
3. **A green test can be lucky.** Make the unlucky order happen on purpose.
4. **Check that the test can say no.** One test here was unable to see the hole it was built for.
5. **Software cannot replace the second thermometer.** With one instrument there is nothing to compare.
6. **An alarm for everything is an alarm for nothing.** 2 580 calls per day would be ignored by lunchtime.
7. **When everything is dark, look at what they share.** Three silent instruments, one gateway.
