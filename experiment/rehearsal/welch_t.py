"""Comparison of two means."""

import numpy as np
from scipy import stats


def welch_t(a, b):
    """Welch's t-test for two independent samples with different variances.

    a, b  the observations of each sample

    Returns a dict with
      statistic  the t statistic for mean(a) - mean(b)
      df         the Welch-Satterthwaite degrees of freedom
      p_value    the two-sided p-value
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)
    statistic = (a.mean() - b.mean()) / np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    return {
        "statistic": statistic,
        "df": df,
        "p_value": 2 * stats.t.sf(abs(statistic), df),
    }
