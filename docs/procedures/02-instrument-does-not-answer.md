# Instrument does not answer

**Codes:** `NO_CONNECTION`, `TIMEOUT`, `MODBUS_ERROR`, `NO_DATA`

## What do you see?

| Code | In plain words | It usually means |
|---|---|---|
| `NO_CONNECTION` | nobody opens the door | power, cable, IP address or port |
| `TIMEOUT` | the door opens, nobody speaks | interface hangs, wrong unit number, overload |
| `MODBUS_ERROR` | it answers "I do not know this register" | wrong register address or model |
| `NO_DATA` | the gateway never mentions it | instrument missing in the gateway configuration |

## Check

1. `./lab status` : is it one instrument, or everything behind one gateway? If it is
   everything, go to [Gateway problems](04-gateway.md).
2. `./lab check TEMP-02` : walks from the name to the database and stops at the first broken step.
3. If the port is open but nothing comes back, `./lab frames TEMP-02` shows whether a question
   leaves and whether an answer arrives.

The same questions with the tools of the operating system:

| Question | Linux | Windows PowerShell |
|---|---|---|
| Do I have the right network? | `ip addr` | `Get-NetIPConfiguration` |
| Does the name have an address? | `getent hosts NAME` | `Resolve-DnsName NAME` |
| Does it answer at all? | `ping -c 4 NAME` | `Test-Connection NAME` |
| Is the port open? | `nc -vz NAME 502` | `Test-NetConnection NAME -Port 502` |

502 is the usual Modbus TCP port. This lab uses 5021 to 5026, because all instruments live in
one container.

## Fix

Real hardware: power, then link light, then IP settings, then port, then register list.
In this simulation: `./lab fault TEMP-02 off`.

## Prove it

`./lab check TEMP-02` ends with "The whole path works". Then close the incident:

```bash
./lab close 1 --by "your name" --cause "what was wrong" --action "what you did"
```
