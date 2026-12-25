"""Credibility premiums."""

import numpy as np


def buhlmann_straub(ratio, weight):
    """Credibility premiums of Buhlmann and Straub (1970).

    ratio   average claim of each group (rows) in each period (columns)
    weight  number of claims, or other exposure, behind each average

    The variance components use the usual unbiased estimators, and a negative variance
    between groups counts as zero. The collective premium is the mean of the group
    averages weighted by their credibility (by volume if the variance between groups is
    zero).

    Returns a dict with
      collective   the collective premium
      within       variance within groups
      between      variance between groups
      credibility  credibility factor of each group
      premium      credibility premium of each group
    """
    x = np.asarray(ratio, dtype=float)
    w = np.asarray(weight, dtype=float)
    groups, periods = x.shape

    volume = w.sum(axis=1)
    total = volume.sum()
    average = (w * x).sum(axis=1) / volume
    overall = np.sum(volume * average) / total

    within = np.sum(w * (x - average[:, None]) ** 2) / (groups * (periods - 1))
    spread = np.sum(volume * (average - overall) ** 2) - (groups - 1) * within
    between = max(0.0, total * spread / (total**2 - np.sum(volume**2)))

    credibility = volume * between / (volume * between + within)
    if between > 0:
        collective = np.sum(credibility * average) / np.sum(credibility)
    else:
        collective = overall
    premium = credibility * average + (1 - credibility) * collective
    return {
        "collective": collective,
        "within": within,
        "between": between,
        "credibility": credibility,
        "premium": premium,
    }
