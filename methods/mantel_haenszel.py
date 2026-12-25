"""Odds ratio adjusted by strata."""

import numpy as np


def mantel_haenszel(tables):
    """Common odds ratio of several 2 x 2 tables (Mantel and Haenszel, 1959).

    tables  array of shape (strata, 2, 2); each table is [[a, b], [c, d]] and its odds
            ratio is a * d / (b * c)

    The standard error is that of Robins, Breslow and Greenland (1986).

    Returns a dict with
      odds_ratio   the common odds ratio
      log_std_err  the standard error of its logarithm
      ci_low       lower end of the 95% confidence interval
      ci_high      upper end of the 95% confidence interval
    """
    tables = np.asarray(tables, dtype=float)
    a, b = tables[:, 0, 0], tables[:, 0, 1]
    c, d = tables[:, 1, 0], tables[:, 1, 1]
    n = a + b + c + d

    r = a * d / n
    s = b * c / n
    p = (a + d) / n
    q = (b + c) / n
    sum_r, sum_s = np.sum(r), np.sum(s)
    odds_ratio = sum_r / sum_s

    variance = (
        np.sum(p * r) / (2 * sum_r**2)
        + np.sum(p * s + q * r) / (2 * sum_r * sum_s)
        + np.sum(q * s) / (2 * sum_s**2)
    )
    log_std_err = np.sqrt(variance)
    margin = 1.959963984540054 * log_std_err
    return {
        "odds_ratio": odds_ratio,
        "log_std_err": log_std_err,
        "ci_low": np.exp(np.log(odds_ratio) - margin),
        "ci_high": np.exp(np.log(odds_ratio) + margin),
    }
