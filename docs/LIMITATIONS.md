# Known limits

## What the simulation cannot show

- No real cables, sensors, noise, dirt or heat. Finding a loose connector with your hands is a
  different skill.
- The faults and the rules were written together. That all of them are found shows that the system
  works as designed, not that it would find every fault in a real laboratory.
- Calibration dates and accuracies are invented.

## What the monitoring cannot see

- Drift is found only for TEMP-01, because only the chamber temperature is measured twice. For
  humidity, pressure, voltage and current, slow drift would stay invisible.
- The limit for the comparison is 0.5 °C, so a smaller difference is not reported.
- The comparison says that two thermometers disagree. It cannot say which one is wrong.
- The first readings of a drift are stored as `good`. A person has to mark that time window.
- The flag `stale` works because these instruments have a sample counter. Many real ones do not.
- After a start or a reconnect the monitor waits 15 seconds before it judges anything.

- A gateway keeps its waiting readings in one file. If its disk is full or broken, they are lost.

## What is missing for real use

| Missing | Why it matters | A first step |
|---|---|---|
| Encrypted MQTT and database traffic | passwords and values can be read on the network | TLS certificates for the broker and the database |
| Messages to people | an incident is only visible to somebody who looks | email or chat for severity `high` |
| Cleaning up old data | about 260 000 new rows, or 36 MB, per day | keep raw data for some months, then only averages |
| Backups on a schedule | `backup.py save` has to be started by hand | a nightly job and a copy on another disk |
| A login per person | names in the equipment log are typed in, not proven | user accounts for the `lab` command |
| Protection against changes | the owner of the database can edit readings | a table that only allows adding, with checksums |
| A second broker and database | each exists once, and its failure stops the live view | decide first how long an outage may last |
| More instruments per gateway | instruments are read one after the other, and a silent one costs half a second. More than four silent ones would exceed the 2 second round | read them in parallel |

This lab is a learning project. It has never run in production.
