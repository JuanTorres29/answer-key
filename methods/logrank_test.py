"""Comparison of two survival curves."""

import numpy as np
from scipy import stats


def logrank_test(time, event, group):
    """Log-rank test that two groups share the same survival curve.

    time   follow-up time of each subject
    event  1 if the event happened at that time, 0 if the subject was censored
    group  label of each subject's group; exactly two different labels

    Tied event times use the hypergeometric variance. No continuity correction.

    Returns a dict with
      observed   events seen in the first group (the label that sorts first)
      expected   events expected in that group if both curves were the same
      statistic  the chi-square statistic, with one degree of freedom
      p_value    its two-sided p-value
    """
    time = np.asarray(time, dtype=float)
    event = np.asarray(event).astype(bool)
    group = np.asarray(group)
    first = group == np.unique(group)[0]

    observed = expected = variance = 0.0
    for t in np.unique(time[event]):
        at_risk = time >= t
        n = np.sum(at_risk)
        n1 = np.sum(at_risk & first)
        d = np.sum(event & (time == t))
        d1 = np.sum(event & (time == t) & first)
        observed += d1
        expected += d * n1 / n
        if n > 1:
            variance += d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1)

    statistic = (observed - expected) ** 2 / variance
    return {
        "observed": observed,
        "expected": expected,
        "statistic": statistic,
        "p_value": stats.chi2.sf(statistic, 1),
    }
