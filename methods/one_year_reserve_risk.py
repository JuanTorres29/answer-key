"""How much the estimate of the claims reserves may move in one year."""

import numpy as np


def one_year_reserve_risk(triangle):
    """One-year risk of the chain-ladder reserves, by Merz and Wuthrich (2008).

    triangle  square array of cumulative claims: one row per origin year (oldest first)
              and one column per development year, with nan in the cells still to come

    The claims development result is the change in the estimated ultimate claims after one
    more year of data. It is expected to be 0; its standard error is the square root of
    the mean square error of prediction around 0. Development factors are weighted by
    volume. The variance parameter of the last development year is extrapolated with
    Mack's rule: the smallest of s[-1]**2 / s[-2], s[-2] and s[-1], where s holds the
    parameters of the earlier development years.

    Returns a dict with
      reserve        claims still to come, by origin year
      std_err        standard error of the one-year result of each origin year
      total_std_err  standard error of the one-year result of all origin years together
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

    # the latest cell of each development year, which joins its volume next year
    latest = np.array([c[n - 1 - k, k] for k in range(n)])
    share = latest[:-1] / (volume + latest[:-1])
    ratio = sigma2 / factor**2

    ultimate = np.array([latest[n - 1 - i] * np.prod(factor[n - 1 - i :]) for i in range(n)])
    mse = np.zeros(n)
    total_mse = 0.0
    for i in range(1, n):
        k = n - 1 - i
        shared = ratio[k] / volume[k]
        shared += np.sum(share[k + 1 :] * ratio[k + 1 :] / volume[k + 1 :])
        mse[i] = ultimate[i] ** 2 * (ratio[k] / latest[k] + shared)
        total_mse += mse[i] + 2 * ultimate[i] * ultimate[i + 1 :].sum() * shared
    return {
        "reserve": ultimate - latest[::-1],
        "std_err": np.sqrt(mse),
        "total_std_err": np.sqrt(total_mse),
    }
