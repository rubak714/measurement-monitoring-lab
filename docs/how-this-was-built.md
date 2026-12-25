# How this was built (the honest version)

I would rather you hear this from me than guess it: an AI assistant did most of the building.

| Decision or work | Who |
|---|---|
| Build a monitoring lab that connects IT infrastructure with measurement technology | Rubaiya, from a suggestion by an AI assistant |
| Python, Linux, MQTT, Docker, Grafana and SQL, for 0 € | Rubaiya, from the same suggestion |
| Simulated data, no claim of real maintenance or calibration experience | Rubaiya |
| Ask for results with real impact numbers | Rubaiya |
| Modbus gateway, two networks, sample counter, serial number check, late delivery | Claude |
| All code and tests | Claude |
| All documents, first version | Claude |
| Fault drills behind [the results](results.md) and [incident reports](incidents/README.md) | run by Claude in a cloud computer |
| [Own runs on an own computer](proof.md) | Rubaiya, a row is filled in when it is done |

## About the notes in the code

The comments that start with "Rubaiya explains" are there because I want my projects to talk to the
reader in simple words. Claude drafted them in my tone, like the other texts here.

Claude is an AI assistant made by Anthropic.
