"""Linear regression with data grouped in two ways."""

import numpy as np


def ols_two_way_cluster(y, X, first, second):
    """Least squares with standard errors clustered in two ways, such as by firm and by year.

    y              outcome of each observation
    X              design matrix, one row per observation (include a column of ones for an
                   intercept)
    first, second  labels of the two groups each observation belongs to

    The covariance is that of Cameron, Gelbach and Miller (2011): clustered by the first
    label, plus clustered by the second, minus clustered by the pairs of labels. Each of
    the three has its own small-sample factor G / (G - 1) * (N - 1) / (N - K), for G groups,
    N observations and K columns.

    Returns a dict with
      coef     the coefficients
      std_err  their standard errors
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n, k = X.shape

    bread = np.linalg.inv(X.T @ X)
    coef = bread @ X.T @ y
    scores = X * (y - X @ coef)[:, None]

    _, first = np.unique(np.asarray(first), return_inverse=True)
    _, second = np.unique(np.asarray(second), return_inverse=True)
    _, pair = np.unique(first * (second.max() + 1) + second, return_inverse=True)

    def clustered(group):
        g = group.max() + 1
        sums = np.zeros((g, k))
        np.add.at(sums, group, scores)
        return g / (g - 1) * (n - 1) / (n - k) * bread @ sums.T @ sums @ bread

    covariance = clustered(first) + clustered(second) - clustered(pair)
    return {"coef": coef, "std_err": np.sqrt(np.diag(covariance))}
