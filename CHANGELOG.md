# Changelog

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
