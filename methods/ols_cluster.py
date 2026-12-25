"""Linear regression with grouped data."""

import numpy as np


def ols_cluster(y, X, cluster):
    """Least squares with standard errors clustered by group.

    y        outcome of each observation
    X        design matrix, one row per observation (include a column of ones for an
             intercept)
    cluster  label of the group each observation belongs to

    The covariance is the sandwich of Liang and Zeger (1986) times the small-sample
    factor G / (G - 1) * (N - 1) / (N - K), for G groups, N observations and K columns.

    Returns a dict with
      coef     the coefficients
      std_err  their standard errors
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    cluster = np.asarray(cluster)
    n, k = X.shape

    bread = np.linalg.inv(X.T @ X)
    coef = bread @ X.T @ y
    residuals = y - X @ coef

    groups = np.unique(cluster)
    meat = np.zeros((k, k))
    for label in groups:
        rows = cluster == label
        score = X[rows].T @ residuals[rows]
        meat += np.outer(score, score)

    g = len(groups)
    factor = g / (g - 1) * (n - 1) / (n - k)
    covariance = factor * bread @ meat @ bread
    return {"coef": coef, "std_err": np.sqrt(np.diag(covariance))}
