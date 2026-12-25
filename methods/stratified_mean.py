"""Population mean from a stratified survey."""

import numpy as np


def stratified_mean(y, stratum, stratum_size):
    """Population mean estimated from a stratified random sample.

    y             value observed on each sampled unit
    stratum       label of the stratum each sampled unit belongs to
    stratum_size  dict with the number of units the population has in each stratum

    Units were drawn at random without replacement inside each stratum, so the variance
    carries the finite population correction.

    Returns a dict with
      mean     the estimated population mean
      std_err  its standard error
    """
    y = np.asarray(y, dtype=float)
    stratum = np.asarray(stratum)
    population = sum(stratum_size.values())

    mean = variance = 0.0
    for label, size in stratum_size.items():
        values = y[stratum == label]
        n = len(values)
        share = size / population
        mean += share * values.mean()
        variance += share**2 * (1 - n / size) * values.var(ddof=1) / n
    return {"mean": mean, "std_err": np.sqrt(variance)}
