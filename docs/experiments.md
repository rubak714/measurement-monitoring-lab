# Experiments: when should an alarm ring?

<!-- Written by experiments/alarm_limits.py. Do not edit the numbers by hand. -->

Both experiments run the simulated instruments for 10 invented days. The noise is
invented too, so the shapes of the curves matter more than the exact numbers.

## 1. How different may two thermometers be?

Claude first set the limit to 0.8 °C, without giving a reason. So the limit went on trial.

![Left: false alarms fall to zero above 0.1 °C. Right: the hours until a drift is noticed grow with the limit](diagrams/alarm-limits.svg)

| Limit | False alarms per day | Hours until a drift of 0.1 °C per hour is noticed |
|---|---|---|
| 0.03 °C | 2320.7 | 0.0 |
| 0.04 °C | 995.4 | 0.0 |
| 0.05 °C | 337.5 | 0.0 |
| 0.06 °C | 89.3 | 0.2 |
| 0.08 °C | 3.1 | 0.2 |
| 0.1 °C | 0.0 | 0.4 |
| 0.15 °C | 0.0 | 1.0 |
| 0.2 °C | 0.0 | 1.5 |
| 0.3 °C | 0.0 | 2.4 |
| 0.4 °C | 0.0 | 3.5 |
| 0.5 °C | 0.0 | 4.6 |
| 0.6 °C | 0.0 | 5.6 |
| 0.8 °C | 0.0 | 7.4 |
| 1.0 °C | 0.0 | 9.3 |

**What the noise says:** 0.1 °C would already be quiet.

**What the data sheets say:** ± 0.3 °C and ± 0.1 °C. Two healthy thermometers may differ by 0.4 °C.
A lower limit would accuse an instrument that keeps its promise.

**Decision:** 0.5 °C, which is the data sheet plus 0.1 °C for noise. The drift is noticed after 4.6
instead of 7.4 hours, and there is still no false alarm in 10 days.

**The surprise:** the statistics alone would have led to a wrong limit. The simulation has no
constant difference between the two thermometers, so it cannot know what the data sheet knows.

## 2. Why three failures in a row?

One answer in 100 gets lost here for no serious reason, at 6 instruments. How often would
somebody be called for nothing?

| Failures in a row | Calls for nothing, per day | Extra waiting time in a real fault |
|---|---|---|
| 1 | 2 580.2 | 0 s |
| 2 | 23.1 | 2 s |
| 3 | 0.6 | 4 s |
| 4 | 0.0 | 6 s |
| 5 | 0.0 | 8 s |

Three is the first number with less than one call per day. Four would be quieter still and
costs only 2 more seconds. For a slow climate chamber that would be fine too. For a machine that
can hurt somebody, waiting is the wrong idea from the start.

This assumes that lost answers are independent. On a bad cable they come in groups, and then
three in a row happens much more often.

## Run it yourself

```bash
pip install -r requirements.txt -r requirements-dev.txt
python experiments/alarm_limits.py
```
