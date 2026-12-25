# 0001: Technology stack

**Status:** accepted, 25 December 2026. Rubaiya chose the stack from a project suggestion by an AI
assistant. The reasons below were written afterwards by Claude.

**Problem:** the lab should connect IT infrastructure with measurement technology, cost nothing, and
start on any computer.

| Part | Chosen | Alternatives | Why it fits here | The price |
|---|---|---|---|---|
| Messages | MQTT | HTTP | the broker notices a lost sender by itself (last will), and keeps messages for a receiver that is away | one more service that can fail |
| Storage | PostgreSQL | SQLite, a time series database | several services use it at once, separate read only account, readings and register in one place | needs a server, and old data is not removed automatically |
| Dashboard | Grafana | an own web page | reads SQL directly, the whole dashboard is one file | it shows data, it does not manage incidents |
| Language | Python | Go, C# | good libraries for Modbus, MQTT and SQL, easy to read | slower, which does not matter for 3 readings per second |
| Operation | Docker Compose | installation by hand, Kubernetes | one command starts everything, also on Windows | hides some Linux administration. Kubernetes would solve a problem that one computer does not have |

**Security:** every service gets its own password from `.env`. MQTT and database traffic are not
encrypted, see [limits](../LIMITATIONS.md).

**Look again when:** the lab grows beyond one computer or keeps data for years.
