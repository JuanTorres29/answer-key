"""Claims reserves from a run-off triangle."""

import numpy as np


def mack_chain_ladder(triangle):
    """Chain-ladder reserves with the standard errors of Mack (1993).

    triangle  square array of cumulative claims: one row per origin year (oldest first)
              and one column per development year, with nan in the cells still to come

    Development factors are weighted by volume. The variance parameter of the last
    development year, which has a single observation, is extrapolated with Mack's rule:
    the smallest of s[-1]**2 / s[-2], s[-2] and s[-1], where s holds the parameters of
    the earlier development years.

    Returns a dict with
      reserve        claims still to come, by origin year
      std_err        standard error of each reserve
      total_std_err  standard error of the sum of all reserves
    """
    c = np.array(triangle, dtype=float)
    n = len(c)

    factor = np.ones(n - 1)
    sigma2 = np.zeros(n - 1)
    volume = np.zeros(n - 1)
    for k in range(n - 1):
        start, end = c[: n - 1 - k, k], c[: n - 1 - k, k + 1]
        volume[k] = start.sum()
        factor[k] = end.sum() / start.sum()
        if k < n - 2:
            sigma2[k] = np.sum(start * (end / start - factor[k]) ** 2) / (n - 2 - k)
    sigma2[-1] = min(sigma2[-3], sigma2[-2])
    if sigma2[-3] > 0:
        sigma2[-1] = min(sigma2[-1], sigma2[-2] ** 2 / sigma2[-3])

    latest = np.array([c[i, n - 1 - i] for i in range(n)])
    for i in range(1, n):
        for k in range(n - 1 - i, n - 1):
            c[i, k + 1] = c[i, k] * factor[k]
    ultimate = c[:, -1]

    ratio = sigma2 / factor**2
    mse = np.zeros(n)
    total_mse = 0.0
    for i in range(1, n):
        years = np.arange(n - 1 - i, n - 1)
        mse[i] = ultimate[i] ** 2 * np.sum(ratio[years] * (1 / c[i, years] + 1 / volume[years]))
        shared = np.sum(2 * ratio[years] / volume[years])
        total_mse += mse[i] + ultimate[i] * ultimate[i + 1 :].sum() * shared
    return {
        "reserve": ultimate - latest,
        "std_err": np.sqrt(mse),
        "total_std_err": np.sqrt(total_mse),
    }
