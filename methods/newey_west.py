"""Linear regression with time series."""

import numpy as np


def newey_west(y, X, lags):
    """Least squares with the standard errors of Newey and West (1987).

    y     outcome in each period, in time order
    X     design matrix, one row per period (include a column of ones for an intercept)
    lags  number of lags kept in the error autocorrelation

    Lag j gets the Bartlett weight 1 - j / (lags + 1). The covariance is multiplied by
    N / (N - K), for N periods and K columns.

    Returns a dict with
      coef     the coefficients
      std_err  their standard errors
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n, k = X.shape

    bread = np.linalg.inv(X.T @ X)
    coef = bread @ X.T @ y
    residuals = y - X @ coef

    scores = X * residuals[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        weight = 1 - lag / (lags + 1)
        gamma = scores[lag:].T @ scores[:-lag]
        meat += weight * (gamma + gamma.T)

    covariance = n / (n - k) * bread @ meat @ bread
    return {"coef": coef, "std_err": np.sqrt(np.diag(covariance))}
