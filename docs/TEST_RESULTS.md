# Test results

Run by Claude on 25 December 2026, version 0.3.0, on Linux in a cloud computer. GitHub repeats the
automatic parts on every push to `main`.

## Unit tests

`pytest`: 92 passed, 0 failed. They run on Linux and Windows on GitHub.

| ID | Objective | Expected | Actual | Status |
|---|---|---|---|---|
| U1 | every kind of bad reading gets the right flag | 8 of 8 flags correct | as expected | pass |
| U2 | a real change of the value is accepted | flag `good` after three equal values | as expected | pass |
| U3 | a dead gateway opens one incident | one incident, three victims named | as expected | pass |
| U4 | a gateway reads real Modbus traffic, with faults | correct value or error name | as expected | pass |
| U5 | broken messages are refused | an explained refusal, no crash | failed in version 0.1.0, as expected now | pass after a [fix](incident-reports/04-bad-message-crash.md) |
| U6 | an instrument answers with too few registers | `modbus_error` | the gateway crashed in 0.1.0, as expected now | pass after a [fix](incident-reports/04-bad-message-crash.md) |
| U7 | a fresh monitor does not blame the broker | no incident | false incident in 0.1.0, as expected now | pass after a fix |
| U8 | the uncertainty matches a calculation by hand | 1.633 | 1.633 | pass |

| U9 | a reading is deleted only after the receipt, survives a restart, arrives twice without harm | one copy in the database | as expected | pass |
| U10 | every case of the detective game can be solved from its clues | 9 of 9 solved | as expected | pass |

## Security check

`python scripts/security_check.py`: 11 of 11 passed.

| ID | Expected | Status |
|---|---|---|
| S1 | login with the right password works | pass |
| S2, S3 | login without or with a wrong password is refused | pass |
| S4 | a gateway may write below its own name | pass |
| S5 | a gateway cannot pretend to be another one | pass |
| S6 | Grafana cannot delete readings | pass |
| S7 | the laptop reaches an instrument (this proves that S8 is a real result) | pass |
| S8, S9 | servers cannot reach instruments, instruments cannot reach the database | pass |
| S10 | only Grafana is published, only on this computer | pass |
| S11 | the services of the lab itself do not run as root | pass |

`pip-audit`: no known security problems in the Python packages on this date.

## Recovery

| ID | Objective | Expected | Actual | Status |
|---|---|---|---|---|
| R1 | save the database and restore the copy into a spare one | same readings | 5513 readings, same checksum | pass |
| R2 | notice a changed reading | a warning | warning shown after one value was changed | pass |
| R3 | restore after all readings were deleted | everything is back | 5513 readings and 51 incidents back | pass |
| R4 | stop the monitor for 20 seconds | no gap | longest pause 2.0 seconds | pass, version 0.1.0. The drill repeats a harder version now |
| R5 | freeze a gateway process | Docker shows `unhealthy`, `GATEWAY_DOWN` opens | as expected | pass |

R2 to R5 were done by hand and are not part of the automatic tests.

## Whole system

`python scripts/drill.py`: see [results of the drill](results.md).

| ID | Objective | Expected | Actual | Status |
|---|---|---|---|---|
| D1 | the broker dies | no hole in the data | version 0.2.0 failed on GitHub with 0 late readings, no hole now | pass after a [fix](incident-reports/05-the-lucky-test.md) |
| D2 | broker, gateway and monitor fail together, the monitor comes back last | no hole in the data | up to 22 seconds missing before, 2.0 seconds between readings now | pass after the same fix |

**A correction:** the results page of version 0.2.0 said that no reading was lost. That was true for
those rounds, and it was partly luck.

## Not tested

| What | Why |
|---|---|
| Starting the lab with Docker Desktop on Windows or macOS | no such computer was available. GitHub runs only the unit tests on Windows |
| `lab.cmd` | needs Docker on Windows |
| Many instruments, or weeks of operation | outside the goal, see [limits](LIMITATIONS.md) |
| Real instruments | there are none in this project |
