# Measurement basics, explained with this lab

**Accuracy** is how close a value is to the truth. **Precision** is how close repeated values
are to each other. During the `drift` fault TEMP-01 stays precise, because its values still sit
close together, but it is no longer accurate.

**Calibration** compares an instrument with a better one and writes down the difference. It
does not repair or change anything. Changing the instrument so that it shows the right value is
called **adjustment**.

**Verification** asks a yes or no question: is this instrument good enough for the job?

**Traceability** is an unbroken chain of calibrations, from the instrument on the bench up to
the national standard. Every link has its own uncertainty.

**Uncertainty** says how far away the truth could reasonably be. A result without it is only
half a result.

## One uncertainty by hand

`./lab uncertainty TEMP-01` does this calculation:

1. **Type A** comes from the scatter of the readings: standard deviation divided by the square
   root of the number of readings.
2. **Type B** comes from other knowledge. The invented data sheet says ± 0.3 °C. If every value
   inside that limit is equally likely, the standard uncertainty is 0.3 / √3 = 0.173 °C.
3. **Combined**: square both, add them, take the square root.
4. **Expanded**: multiply by k = 2. For a normal distribution this covers about 95 %.

More readings make type A smaller, and type B does not move. That is why a cheap thermometer
does not become a good one, however often you read it.

One trap: 30 readings take a minute, and the chamber temperature moves a little during that
minute. The scatter then contains real change, not only noise, and type A looks too large. Repeated
readings only describe the instrument when the measured thing stands still.

This is a simplified budget. A real one also includes the calibration certificate, resolution,
drift since the last calibration and the conditions in the room.

## Which fault breaks what?

| Fault | Is there a value? | Is the value believable? | How the lab notices |
|---|---|---|---|
| `offline`, `timeout` | no | | the gateway gets no answer |
| `sensor_open` | no | | status word |
| `out_of_range` | yes | no | measuring range |
| `spike` | yes | no | distance to the last good values |
| `stale` | yes | yes, and it is wrong | the sample counter stands still |
| `wrong_device` | yes | yes, and it is the wrong instrument | serial number |
| `drift` | yes | yes, and it is wrong | comparison with a second thermometer |

The last three are the dangerous ones. Nobody sees them by looking at the number.
