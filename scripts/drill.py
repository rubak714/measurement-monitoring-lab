# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""Break the running lab on purpose and measure whether, and how fast, it notices.

Run it from the main folder:  python scripts/drill.py
It needs only Python and Docker. One round takes about four minutes.
Three rounds and a results page:  python scripts/drill.py --rounds 3 --write docs/results.md

Every wave names exactly the incidents that should appear. A missing incident fails the
drill, and an extra one fails it too, because false alarms are also a fault.
"""

import argparse
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import median

# I call this a fire drill. We ring the alarm on purpose, on a quiet day, and look at
# the clock. A good drill also checks that nobody rings the bell when there is no fire.
DETECT_LIMIT = 60
RECOVER_LIMIT = 100
LATE_SECONDS = 14   # a gateway repeats unconfirmed readings every 10 seconds
GAP_LIMIT = 5   # a longer pause than this means that readings were lost
WORST_TITLE = "Broker, gateway and monitor fail together"
DATABASE_TITLE = "The database dies for 20 seconds"

# (title, faults to inject, services to stop, incidents that must appear)
WAVES = [
    ("Five instruments fail in five different ways",
     {"TEMP-02": "timeout", "HUM-01": "sensor_open", "PRES-01": "out_of_range",
      "VOLT-01": "stale", "CURR-01": "offline"}, [],
     {"TIMEOUT TEMP-02", "SENSOR_FAULT HUM-01", "OUT_OF_RANGE PRES-01", "STALE VOLT-01",
      "NO_CONNECTION CURR-01"}),
    ("Drift, a swapped instrument, a loose contact and a wrong gateway clock",
     {"TEMP-01": "drift", "HUM-01": "wrong_device", "CURR-01": "spike", "gateway-b": "clock"}, [],
     {"DISAGREEMENT TEMP-01", "WRONG_DEVICE HUM-01", "SPIKE CURR-01", "CLOCK_WRONG gateway-b"}),
    ("A gateway dies", {}, ["gateway-b"], {"GATEWAY_DOWN gateway-b"}),
    ("The broker dies", {}, ["broker"], {"BROKER_DOWN broker"}),
]


def compose(*args):
    done = subprocess.run(["docker", "compose", *args], capture_output=True, text=True,
                          encoding="utf-8")
    if done.returncode:
        sys.exit(f"docker compose {' '.join(args)} failed:\n{done.stderr}")
    return done.stdout.strip()


def sql(query):
    return compose("exec", "-T", "db", "psql", "-U", "lab", "-At", "-c", query)


def lab(*args):
    return compose("exec", "-T", "laptop", "python", "-m", "measurelab.cli", *args)


def now():
    """Always use the database clock, so that all times fit together."""
    return float(sql("SELECT extract(epoch FROM clock_timestamp())"))


def active():
    return set(sql("SELECT code || ' ' || subject FROM incidents "
                   "WHERE cleared_at IS NULL").splitlines())


def wait_for(expected, limit):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        # Exactly these incidents. Not one less, and not one more.
        if active() == expected:
            return True
        time.sleep(1)
    return False


def measure_outage(start):
    """Look for holes in the stored readings, and count the late ones.

    The window opens 6 seconds before the outage. Without that, a hole right at the beginning
    stays invisible, and this drill once said "no gap" while readings were missing.
    """
    gap, stored, late = sql(f"""
        SELECT max(gap), count(*), count(*) FILTER (WHERE buffered) FROM (
            SELECT buffered, extract(epoch FROM measured_at - lag(measured_at)
                OVER (PARTITION BY instrument_id ORDER BY measured_at)) AS gap
            FROM readings WHERE measured_at > to_timestamp({start - 6})) AS pauses""").split("|")
    print(f"  {stored} readings stored, {late} of them delivered late, "
          f"longest gap {float(gap):.1f} s")
    return {"gap": float(gap), "stored": int(stored), "late": int(late)}


def run_wave(title, faults, services, expected, noticed):
    """Break things, wait for the incidents, repair, wait for silence."""
    print(f"\n{title}", flush=True)
    start = now()
    for target, fault in faults.items():
        lab("fault", target, fault)
    if services:
        compose("kill", *services)
    found = wait_for(expected, DETECT_LIMIT)
    # Stay longer: a false alarm may come late, and an outage should last a while.
    time.sleep(20 if services else 6)
    seen = {}
    for row in sql(f"""SELECT code || ' ' || subject, extract(epoch FROM opened_at) - {start}
                       FROM incidents WHERE opened_at > to_timestamp({start})
                       ORDER BY opened_at""").splitlines():
        name, seconds = row.split("|")
        seen[name] = float(seconds)
        noticed[name].append(float(seconds))
        print(f"  {name:28} noticed after {float(seconds):.0f} s")
    for name in expected - seen.keys():
        print(f"  MISSING      {name}")
    for name in seen.keys() - expected:
        print(f"  FALSE ALARM  {name}")

    # Drill is over. Put everything back and see if the lab calms down by itself.
    lab("fault", "clear")
    if services:
        compose("up", "-d", "--no-build", "--no-deps", *services)
    repaired = now()
    recovered = wait_for(set(), RECOVER_LIMIT)
    print(f"  all clear {now() - repaired:.0f} s after the repair" if recovered
          else f"  NOT RECOVERED: {active()}")
    return found and recovered and seen.keys() == expected, start


def database_outage():
    print(f"\n{DATABASE_TITLE}", flush=True)
    start = now()
    compose("kill", "db")
    time.sleep(20)
    compose("up", "-d", "--no-build", "--wait", "db")
    time.sleep(LATE_SECONDS)
    outage = measure_outage(start)
    return outage["gap"] < GAP_LIMIT and wait_for(set(), RECOVER_LIMIT), outage


def worst_case():
    """The broker forgets everything, a gateway restarts, and the monitor comes back last."""
    print(f"\n{WORST_TITLE}", flush=True)
    start = now()
    compose("exec", "-T", "broker", "rm", "-f", "/mosquitto/data/mosquitto.db")
    compose("kill", "broker")
    compose("pause", "monitor")
    time.sleep(10)
    compose("kill", "gateway-a")
    compose("up", "-d", "--no-build", "--no-deps", "gateway-a", "broker")
    time.sleep(9)   # the gateways are back and send, and nobody is listening
    compose("unpause", "monitor")
    time.sleep(5 + LATE_SECONDS)
    outage = measure_outage(start)
    return outage["gap"] < GAP_LIMIT and wait_for(set(), RECOVER_LIMIT), outage


def results_page(rounds, noticed, outages, wrong, missed, bad, incidents):
    """Build docs/results.md. Nobody types these numbers by hand."""
    times = [value for values in noticed.values() for value in values]
    broken = sum(len(wave[3]) for wave in WAVES) * rounds
    lines = [
        "# Results", "",
        "<!-- Written by scripts/drill.py. Do not edit the numbers by hand. -->", "",
        f"These numbers come from {rounds} rounds of `scripts/drill.py` against the running lab.",
        "Everything is simulated. The faults and the rules were written together, so finding all",
        "of them shows that the system works as designed. It is no promise for a real laboratory.",
        "", "| Question | Result |", "|---|---|",
        f"| Faults and outages noticed | {broken - missed} of {broken} |",
        f"| False alarms during the drill | {wrong} |",
        f"| Typical time until an incident opens (median) | {median(times):.0f} s |",
        f"| Slowest | {max(times):.0f} s |",
        f"| Bad readings grouped into incidents | {bad} readings became {incidents} incidents |",
    ]
    for name, values in outages.items():
        lines.append(f"| {name}: longest gap in the data | "
                     f"{max(value['gap'] for value in values):.1f} s "
                     f"(one reading every 2 s is normal) |")
        if any(value["late"] for value in values):
            lines.append(f"| {name}: readings delivered late instead of lost | "
                         f"{sum(value['late'] for value in values)} |")
    lines += ["", "## Time until each problem was noticed", "",
              "| Incident | Fastest | Median | Slowest |", "|---|---|---|---|"]
    for name, values in sorted(noticed.items(), key=lambda item: median(item[1])):
        lines.append(f"| `{name}` | {min(values):.0f} s | {median(values):.0f} s "
                     f"| {max(values):.0f} s |")
    lines += ["", "## Run it yourself", "", "```bash",
              f"python scripts/drill.py --rounds {rounds} --write docs/results.md", "```", ""]
    return "\n".join(lines)


def summary_table(page):
    """Return the first table of the results page."""
    return page[page.index("| Question"):page.index("\n\n## Time until")]


def copy_table_to_readme(results, readme="README.md"):
    """Put the summary table between the two markers in the README."""
    table = summary_table(Path(results).read_text(encoding="utf-8"))
    text = Path(readme).read_text(encoding="utf-8")
    before, rest = text.split("<!-- results:start -->")
    after = rest.split("<!-- results:end -->")[1]
    Path(readme).write_text(f"{before}<!-- results:start -->\n{table}\n<!-- results:end -->{after}",
                            encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description="Break the lab and measure how it reacts")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--write", metavar="FILE", help="save a results page")
    args = parser.parse_args()
    if not wait_for(set(), 40):
        sys.exit(f"Please start with a healthy lab. Active now: {active()}")

    begin, results = now(), []
    noticed, outages = defaultdict(list), defaultdict(list)
    for number in range(args.rounds):
        if args.rounds > 1:
            print(f"\n===== Round {number + 1} of {args.rounds} =====")
        for wave in WAVES:
            passed, start = run_wave(*wave, noticed)
            if "broker" in wave[2]:
                time.sleep(LATE_SECONDS)
                outage = measure_outage(start)
                outages["Broker outage"].append(outage)
                passed = passed and outage["gap"] < GAP_LIMIT and outage["late"] > 0
            results.append((wave[0], passed))
        passed, outage = database_outage()
        results.append((DATABASE_TITLE, passed))
        outages["Database outage"].append(outage)
        passed, outage = worst_case()
        results.append((WORST_TITLE, passed))
        outages["Broker, gateway and monitor together"].append(outage)

    print()
    for title, passed in results:
        print(f"{'PASS' if passed else 'FAIL'}  {title}")
    if args.write:
        expected = {name for wave in WAVES for name in wave[3]}
        wrong = sum(len(times) for name, times in noticed.items() if name not in expected)
        missed = sum(max(0, args.rounds - len(noticed[name])) for name in expected)
        bad, incidents = sql(f"""SELECT
            (SELECT count(*) FROM readings WHERE flag <> 'good'
                AND received_at > to_timestamp({begin})),
            (SELECT count(*) FROM incidents WHERE opened_at > to_timestamp({begin}))""").split("|")
        with open(args.write, "w", encoding="utf-8", newline="\n") as page:
            page.write(results_page(args.rounds, noticed, outages, wrong, missed, bad, incidents))
        copy_table_to_readme(args.write)
    sys.exit(0 if all(passed for _, passed in results) else 1)


if __name__ == "__main__":
    main()
