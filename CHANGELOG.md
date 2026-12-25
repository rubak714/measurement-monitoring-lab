# Changelog

## 0.3.0, 25 December 2026

- Fixed: readings were lost when the broker came back before the monitor. A gateway now keeps every
  reading in a file until the monitor confirms that it is stored.
- Fixed: a gateway that restarted during an outage lost its waiting readings.
- Fixed: the drill could not see a hole at the beginning of an outage.
- Added: a worst case in the drill, where broker, gateway and monitor fail together.
- Added: experiments about alarm limits and simple checks, and a detective game without Docker.
- Added: [Rubaiya's Engineering Footprints](docs/FOOTPRINTS.md).
- Changed: the limit between the two thermometers is 0.5 °C instead of 0.8 °C.

## 0.2.0, 25 December 2026

- Fixed: a badly formed message could stop the monitor, and a short answer from an instrument could stop
  a gateway.
- Fixed: every restart of the monitor opened a false `BROKER_DOWN` incident.
- Added: health checks, log lines with time and level, backup and restore, security checks.
- Added: decision records, diagrams, troubleshooting tree, test results, known limits.
- Changed: source code is in `src/`, service settings are in `infrastructure/`.

## 0.1.0, 25 December 2026

- First version: six simulated instruments, two gateways, monitor, database, dashboard, `lab` command,
  procedures and fault drill.
