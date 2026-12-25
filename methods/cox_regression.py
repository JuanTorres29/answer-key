"""Regression for survival times."""

import numpy as np


def cox_regression(time, event, X):
    """Cox proportional hazards regression, with Efron's handling of tied times.

    time   follow-up time of each subject
    event  1 if the event happened at that time, 0 if the subject was censored
    X      covariates, one row per subject and one column per covariate (no column of ones)

    A subject censored at time t is still at risk at t. The partial likelihood is
    maximised with Newton's method.

    Returns a dict with
      coef          the coefficients (logarithms of the hazard ratios)
      std_err       their standard errors, from the observed information
      lr_statistic  likelihood-ratio statistic against the model without covariates
    """
    time = np.asarray(time, dtype=float)
    event = np.asarray(event).astype(bool)
    X = np.asarray(X, dtype=float)
    X = X - X.mean(axis=0)
    k = X.shape[1]

    def likelihood(coef):
        risk = np.exp(X @ coef)
        value, score, information = 0.0, np.zeros(k), np.zeros((k, k))
        for t in np.unique(time[event]):
            at_risk = time >= t
            died = event & (time == t)
            deaths = died.sum()
            value += np.sum(X[died] @ coef)
            score += X[died].sum(axis=0)
            for j in range(deaths):
                weight = risk * (at_risk - j / deaths * died)
                total = weight.sum()
                mean = weight @ X / total
                value -= np.log(total)
                score -= mean
                information += (X.T * weight) @ X / total - np.outer(mean, mean)
        return value, score, information

    coef = np.zeros(k)
    value, score, information = likelihood(coef)
    start = value
    for _ in range(50):
        step = np.linalg.solve(information, score)
        coef = coef + step
        value, score, information = likelihood(coef)
        if np.max(np.abs(step)) < 1e-10:
            break
    return {
        "coef": coef,
        "std_err": np.sqrt(np.diag(np.linalg.inv(information))),
        "lr_statistic": 2 * (value - start),
    }
