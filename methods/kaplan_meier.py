"""Survival curve by the product-limit method."""

import numpy as np


def kaplan_meier(time, event):
    """Kaplan-Meier survival curve with Greenwood standard errors.

    time   follow-up time of each subject
    event  1 if the event happened at that time, 0 if the subject was censored

    A subject censored at time t is still at risk at t.

    Returns a dict with
      time      the distinct times at which at least one event happened, in order
      survival  the estimated probability of surviving past each of those times
      std_err   its standard error by Greenwood's formula (nan once the curve is zero)
    """
    time = np.asarray(time, dtype=float)
    event = np.asarray(event).astype(bool)

    times = np.unique(time[event])
    survival, std_err = [], []
    s, total = 1.0, 0.0
    for t in times:
        at_risk = np.sum(time >= t)
        deaths = np.sum(event & (time == t))
        s *= 1 - deaths / at_risk
        if deaths < at_risk:
            total += deaths / (at_risk * (at_risk - deaths))
        else:
            total = np.nan
        survival.append(s)
        std_err.append(s * np.sqrt(total))
    return {
        "time": times,
        "survival": np.array(survival),
        "std_err": np.array(std_err),
    }
