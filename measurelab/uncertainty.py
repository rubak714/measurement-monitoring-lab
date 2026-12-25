"""A small measurement uncertainty calculation, for learning.

It follows the basic idea of the GUM (the international guide on uncertainty):
combine what the scatter tells us with what the data sheet tells us.

Code written by Claude (AI). Idea and direction: Rubaiya.
"""

import math
from statistics import mean, stdev


def uncertainty_budget(values, accuracy_limit):
    """Return the mean, both uncertainty parts and the expanded uncertainty with k = 2."""
    if len(values) < 2:
        raise ValueError("at least two readings are needed")
    type_a = stdev(values) / math.sqrt(len(values))   # from the scatter of the readings
    type_b = accuracy_limit / math.sqrt(3)            # from the data sheet, rectangular shape
    combined = math.hypot(type_a, type_b)
    return {"n": len(values), "mean": mean(values), "type_a": type_a, "type_b": type_b,
            "combined": combined, "expanded": 2 * combined}
