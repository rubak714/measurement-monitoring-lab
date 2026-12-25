# I set the idea and the direction. Claude, an AI assistant, wrote the code. (Rubaiya)
"""A small measurement uncertainty calculation, for learning.

It follows the basic idea of the GUM (the international guide on uncertainty):
combine what the scatter tells us with what the data sheet tells us.
"""

import math
from statistics import mean, stdev


# If I ask ten friends to measure the same table, I get ten slightly different
# answers. Uncertainty is the honest sentence "about this long, give or take a little".
def uncertainty_budget(values, accuracy_limit):
    """Return the mean, both uncertainty parts and the expanded uncertainty with k = 2."""
    if len(values) < 2:
        raise ValueError("at least two readings are needed")
    type_a = stdev(values) / math.sqrt(len(values))   # from the scatter of the readings
    type_b = accuracy_limit / math.sqrt(3)            # from the data sheet, rectangular shape
    # Two doubts do not simply add up. They combine like the two short sides of a triangle.
    combined = math.hypot(type_a, type_b)
    return {"n": len(values), "mean": mean(values), "type_a": type_a, "type_b": type_b,
            "combined": combined, "expanded": 2 * combined}
