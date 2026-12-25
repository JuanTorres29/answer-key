"""Multiple testing."""

import numpy as np


def benjamini_hochberg(p_values):
    """Adjusted p-values of Benjamini and Hochberg (1995).

    p_values  one p-value per hypothesis, in any order

    Rejecting every hypothesis whose adjusted value is at or below q keeps the false
    discovery rate at q.

    Returns a dict with
      adjusted  the adjusted p-values, in the order of the input
    """
    p = np.asarray(p_values, dtype=float)
    m = len(p)
    order = np.argsort(p)

    adjusted = p[order] * m / np.arange(1, m + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1]
    adjusted = np.minimum(adjusted, 1.0)

    result = np.empty(m)
    result[order] = adjusted
    return {"adjusted": result}
