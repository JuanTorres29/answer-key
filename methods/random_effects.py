"""Pooling of study results."""

import numpy as np


def random_effects(estimate, variance):
    """Random-effects meta-analysis by the method of DerSimonian and Laird (1986).

    estimate  effect reported by each study
    variance  its sampling variance (the squared standard error)

    Returns a dict with
      mean     the pooled effect
      std_err  its standard error
      tau2     the variance between studies, never below zero
      q        Cochran's Q
      i2       percentage of the variation that is due to differences between studies
    """
    y = np.asarray(estimate, dtype=float)
    v = np.asarray(variance, dtype=float)

    w = 1 / v
    fixed = np.sum(w * y) / np.sum(w)
    q = np.sum(w * (y - fixed) ** 2)
    df = len(y) - 1
    c = np.sum(w) - np.sum(w**2) / np.sum(w)
    tau2 = max(0.0, (q - df) / c)
    i2 = max(0.0, 100 * (q - df) / q) if q > 0 else 0.0

    w_star = 1 / (v + tau2)
    mean = np.sum(w_star * y) / np.sum(w_star)
    std_err = np.sqrt(1 / np.sum(w_star))
    return {"mean": mean, "std_err": std_err, "tau2": tau2, "q": q, "i2": i2}
