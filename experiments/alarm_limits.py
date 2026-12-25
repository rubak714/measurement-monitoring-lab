# I set the idea and the direction. Claude, an AI assistant, wrote the code.
"""Two experiments about one question: when should an alarm ring?

    python experiments/alarm_limits.py

It uses the real rules and the simulated instruments with an invented clock, so ten days pass in
less than a minute. It writes docs/experiments.md and docs/diagrams/alarm-limits.svg.
"""

import random
import sys
from pathlib import Path
from statistics import median

sys.path.insert(0, "src")

from measurelab import rules  # noqa: E402
from measurelab.config import POLL_SECONDS, load_register  # noqa: E402
from measurelab.instruments import SimulatedInstrument  # noqa: E402

DAYS = 10
POLLS_PER_DAY = int(86_400 / POLL_SECONDS)
LIMITS = [0.03, 0.04, 0.05, 0.06, 0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]
DRIFT_PER_HOUR = 0.1     # °C, slow enough that nobody sees it on a screen
LOST_ANSWERS = 0.01      # one answer in a hundred gets lost, for no serious reason
OLD_LIMIT, NEW_LIMIT = 0.8, 0.5


def differences(register, polls, drift_per_hour=0.0):
    """Yield (hours, difference) exactly as the monitor would calculate it."""
    pair = [register["TEMP-01"], register["TEMP-02"]]
    devices = [SimulatedInstrument(spec) for spec in pair]
    states = [rules.InstrumentState() for _ in pair]
    for poll in range(polls):
        now = poll * POLL_SECONDS
        for spec, device, state in zip(pair, devices, states, strict=True):
            value, status, counter, serial = device.measure(now)
            if spec.id == "TEMP-01":
                value += drift_per_hour * now / 3600
            rules.judge(spec, state, {"value": value, "status": status, "counter": counter,
                                      "serial": serial})
        if poll >= rules.COMPARE_READINGS:
            ours, other = states
            yield now / 3600, abs(median(ours.comparable) - median(other.comparable))


def compare_experiment(register):
    """For every limit: false alarms per day, and hours until a slow drift is noticed."""
    false_alarms = dict.fromkeys(LIMITS, 0)
    above = dict.fromkeys(LIMITS, False)
    for _, difference in differences(register, DAYS * POLLS_PER_DAY):
        for limit in LIMITS:
            if difference > limit and not above[limit]:
                false_alarms[limit] += 1
            above[limit] = difference > limit
    noticed = {}
    for hours, difference in differences(register, POLLS_PER_DAY // 2, DRIFT_PER_HOUR):
        for limit in LIMITS:
            if limit not in noticed and difference > limit:
                noticed[limit] = hours
        if len(noticed) == len(LIMITS):
            break
    return [(limit, false_alarms[limit] / DAYS, noticed[limit]) for limit in LIMITS]


def in_a_row_experiment(instruments):
    """How many false incidents per day, if 1, 2, 3 ... lost answers in a row are enough?"""
    result = []
    for needed in range(1, 6):
        opened = 0
        for _ in range(instruments):
            row = 0
            for _ in range(DAYS * POLLS_PER_DAY):
                row = row + 1 if random.random() < LOST_ANSWERS else 0
                opened += row == needed
        result.append((needed, opened / DAYS, (needed - 1) * POLL_SECONDS))
    return result


def panel(left, title, limits, values, ticks, data_sheet, notes=()):
    """One chart as SVG text. Every coordinate comes from the same two small functions."""
    ink, muted, blue, line = "#0b0b0b", "#52514e", "#2a78d6", "#e1e0d9"
    width, top, bottom = 430, 60, 320

    def x(limit):
        return round(left + width * limit / 1.05, 1)

    def y(value):
        return round(bottom - (bottom - top) * value / (ticks[-1] * 1.05), 1)

    parts = [f'<text x="{left}" y="34" font-size="15" font-weight="bold" fill="{ink}">{title}</text>',
             f'<rect x="{left}" y="{top}" width="{x(data_sheet) - left:.1f}" '
             f'height="{bottom - top}" fill="{line}" opacity="0.55"/>']
    for tick in ticks:
        parts.append(f'<path d="M{left} {y(tick)}h{width}" stroke="{line if tick else muted}"/>')
        parts.append(f'<text x="{left - 8}" y="{y(tick) + 4}" text-anchor="end" fill="{muted}">'
                     f"{tick}</text>")
    for limit in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
        parts.append(f'<text x="{x(limit)}" y="{bottom + 20}" text-anchor="middle" fill="{muted}">'
                     f"{limit}</text>")
    parts.append(f'<text x="{left + width / 2}" y="{bottom + 44}" text-anchor="middle" '
                 f'fill="{muted}">alarm limit for the difference, °C</text>')
    points = [(x(limit), y(value)) for limit, value in zip(limits, values, strict=True)]
    parts.append(f'<polyline points="{" ".join(f"{a},{b}" for a, b in points)}" fill="none" '
                 f'stroke="{blue}" stroke-width="2"/>')
    parts += [f'<circle cx="{a}" cy="{b}" r="4" fill="{blue}" stroke="#fcfcfb"/>' for a, b in points]
    for limit, value, words, anchor in notes:
        parts.append(f'<text x="{x(limit)}" y="{y(value)}" text-anchor="{anchor}" fill="{ink}">'
                     f"{words}</text>")
    return parts


def draw(rows, data_sheet, path):
    limits = [row[0] for row in rows]
    hours = {row[0]: row[2] for row in rows}
    grey = [(0.13, 2300, "grey: two thermometers may differ", "start"),
            (0.13, 2140, "this much and both be fine", "start")]
    marks = [(limit - 0.03, hours[limit] + 0.3, f"{words}: {hours[limit]:.1f} h", "end")
             for limit, words in ((OLD_LIMIT, "first limit"), (NEW_LIMIT, "new limit"))]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 380" font-size="13" '
             'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
             '<rect width="1040" height="380" rx="10" fill="#fcfcfb"/>',
             *panel(65, "False alarms per day, healthy pair", limits, [row[1] for row in rows],
                    [0, 500, 1000, 1500, 2000, 2500], data_sheet, grey),
             *panel(580, "Hours until a slow drift is noticed", limits, list(hours.values()),
                    [0, 2, 4, 6, 8, 10], data_sheet, marks), "</svg>"]
    path.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")


def page(rows, in_a_row, data_sheet):
    by_limit = {row[0]: row for row in rows}
    old, new = by_limit[OLD_LIMIT], by_limit[NEW_LIMIT]
    lines = [
        "# Experiments: when should an alarm ring?", "",
        "<!-- Written by experiments/alarm_limits.py. Do not edit the numbers by hand. -->", "",
        f"Both experiments run the simulated instruments for {DAYS} invented days. The noise is",
        "invented too, so the shapes of the curves matter more than the exact numbers.", "",
        "## 1. How different may two thermometers be?", "",
        "Claude first set the limit to 0.8 °C, without giving a reason. So the limit went on trial.", "",
        "![Left: false alarms fall to zero above 0.1 °C. Right: the hours until a drift is noticed "
        "grow with the limit](diagrams/alarm-limits.svg)", "",
        "| Limit | False alarms per day | Hours until a drift of "
        f"{DRIFT_PER_HOUR} °C per hour is noticed |",
        "|---|---|---|"]
    lines += [f"| {limit} °C | {false:.1f} | {hours:.1f} |" for limit, false, hours in rows]
    lines += [
        "", "**What the noise says:** 0.1 °C would already be quiet.", "",
        f"**What the data sheets say:** ± 0.3 °C and ± 0.1 °C. Two healthy thermometers may differ by "
        f"{data_sheet:.1f} °C.",
        "A lower limit would accuse an instrument that keeps its promise.", "",
        f"**Decision:** {NEW_LIMIT} °C, which is the data sheet plus 0.1 °C for noise. The drift is "
        f"noticed after {new[2]:.1f}",
        f"instead of {old[2]:.1f} hours, and there is still no false alarm in {DAYS} days.", "",
        "**The surprise:** the statistics alone would have led to a wrong limit. The simulation has no",
        "constant difference between the two thermometers, so it cannot know what the data sheet knows.",
        "", "## 2. Why three failures in a row?", "",
        f"One answer in {round(1 / LOST_ANSWERS)} gets lost here for no serious reason, at "
        "6 instruments. How often would",
        "somebody be called for nothing?", "",
        "| Failures in a row | Calls for nothing, per day | Extra waiting time in a real fault |",
        "|---|---|---|"]
    lines += [f"| {needed} | {calls:,.1f} | {wait:.0f} s |".replace(",", " ")
              for needed, calls, wait in in_a_row]
    lines += [
        "", "Three is the first number with less than one call per day. Four would be quieter still and",
        "costs only 2 more seconds. For a slow climate chamber that would be fine too. For a machine that",
        "can hurt somebody, waiting is the wrong idea from the start.", "",
        "This assumes that lost answers are independent. On a bad cable they come in groups, and then",
        "three in a row happens much more often.", "",
        "## Run it yourself", "", "```bash", "pip install -r requirements.txt",
        "python experiments/alarm_limits.py", "```", ""]
    return "\n".join(lines)


def main():
    random.seed(714)
    register = load_register("config/equipment.yaml")
    data_sheet = register["TEMP-01"].accuracy + register["TEMP-02"].accuracy
    rows = compare_experiment(register)
    in_a_row = in_a_row_experiment(len(register))
    draw(rows, data_sheet, Path("docs/diagrams/alarm-limits.svg"))
    Path("docs/experiments.md").write_text(page(rows, in_a_row, data_sheet), encoding="utf-8",
                                           newline="\n")
    print("Wrote docs/experiments.md")


if __name__ == "__main__":
    main()
