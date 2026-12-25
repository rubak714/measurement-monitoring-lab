# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""Try to do forbidden things in the running lab, and make sure that they fail.

Run it from the main folder:  python scripts/security_check.py
"""

import json
import subprocess
import sys

# I check a lock by pulling the door handle, not by looking at the lock.
CONNECT = """
import os, sys, time
import paho.mqtt.client as mqtt
answer = []
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="security-check")
user, password = sys.argv[1:3]
if user: client.username_pw_set(user, password.replace("REAL", os.environ["GATEWAY_PASSWORD"]))
client.on_connect = lambda c, u, f, reason, p: answer.append(reason)
client.connect("broker")
client.loop_start()
time.sleep(1.5)
"""
FORGE = CONNECT + """
import json
for topic in sys.argv[3:]:
    message = {"ts": time.time(), "value": 55.5, "status": 0, "counter": 1, "serial": 1}
    client.publish(topic, json.dumps(message), qos=1)
time.sleep(1.5)
"""
REACH = """
import socket, sys
try:
    socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=2).close()
    print("open")
except OSError:
    print("closed")
"""


def compose(*args, check=True):
    done = subprocess.run(["docker", "compose", *args], capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f"docker compose {' '.join(args)} failed:\n{done.stderr}")
    return done.stdout.strip() if check else done


def python(service, code, *args):
    return compose("exec", "-T", service, "python", "-c", code, *args)


def login(user, password):
    return python("gateway-a", CONNECT + "print(answer[0])", user, password)


def forged(instrument):
    return int(compose("exec", "-T", "db", "psql", "-U", "lab", "-At", "-c",
                       f"SELECT count(*) FROM readings WHERE instrument_id = '{instrument}' "
                       "AND value = 55.5 AND received_at > now() - interval '20 s'"))


def database_write():
    done = compose("exec", "-T", "db", "psql", "-U", "grafana_reader", "-d", "lab", "-c",
                   "DELETE FROM readings", check=False)
    return done.returncode != 0 and "permission denied" in done.stderr


def published_ports():
    """Every port that the host offers, as address:port."""
    services = [json.loads(line) for line in compose("ps", "--format", "json").splitlines()]
    return {f"{port['URL']}:{port['PublishedPort']}" for service in services
            for port in service.get("Publishers") or [] if port["PublishedPort"]}


def main():
    python("gateway-a", FORGE, "gateway-a", "REAL", "lab/gateway-a/TEMP-01",
           "lab/gateway-b/PRES-01")
    checks = [
        ("S1", "MQTT login with the right password works", login("gateway-a", "REAL") == "Success"),
        ("S2", "MQTT login without a password is refused", login("", "") == "Not authorized"),
        ("S3", "MQTT login with a wrong password is refused",
         login("gateway-a", "wrong") == "Not authorized"),
        ("S4", "gateway-a may write below its own name", forged("TEMP-01") == 1),
        ("S5", "gateway-a cannot pretend to be gateway-b", forged("PRES-01") == 0),
        ("S6", "Grafana cannot delete readings", database_write()),
        ("S7", "the laptop reaches an instrument",
         python("laptop", REACH, "instruments", "5021") == "open"),
        ("S8", "the monitor cannot reach an instrument",
         python("monitor", REACH, "instruments", "5021") == "closed"),
        ("S9", "an instrument cannot reach the database",
         python("instruments", REACH, "db", "5432") == "closed"),
        ("S10", "only Grafana is published, and only on this computer",
         published_ports() == {"127.0.0.1:3000"}),
        ("S11", "the services of the lab itself do not run as root",
         all(compose("exec", "-T", name, "id", "-u") != "0"
             for name in ("instruments", "gateway-a", "gateway-b", "monitor", "laptop"))),
    ]
    for number, title, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {number:4} {title}")
    sys.exit(0 if all(passed for _, _, passed in checks) else 1)


if __name__ == "__main__":
    main()
