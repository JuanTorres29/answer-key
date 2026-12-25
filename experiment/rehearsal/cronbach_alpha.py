"""Reliability of a questionnaire."""

import numpy as np


def cronbach_alpha(items):
    """Cronbach's alpha of a scale.

    items  one row per respondent and one column per item, without missing values

    Returns a dict with
      alpha           Cronbach's alpha with the variances of the raw items
      standardized    alpha of the standardized items, from their mean correlation
    """
    x = np.asarray(items, dtype=float)
    n, k = x.shape
    item_variances = x.var(axis=0, ddof=1)
    total_variance = x.sum(axis=1).var(ddof=1)
    alpha = k / (k - 1) * (1 - item_variances.sum() / total_variance)

    correlation = np.corrcoef(x, rowvar=False)
    mean_r = (correlation.sum() - k) / (k * (k - 1))
    standardized = k * mean_r / (1 + (k - 1) * mean_r)
    return {"alpha": alpha, "standardized": standardized}
