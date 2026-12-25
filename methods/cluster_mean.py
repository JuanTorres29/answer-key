"""Population mean from a cluster survey."""

import numpy as np


def cluster_mean(y, cluster, clusters_in_population):
    """Population mean per unit estimated from a one-stage cluster sample.

    y                       value observed on each unit
    cluster                 label of the cluster each unit belongs to
    clusters_in_population  number of clusters in the population

    Clusters were drawn at random without replacement and every unit of a sampled
    cluster was observed. The mean is a ratio of two totals, so its variance comes from
    the linearised cluster totals, with the finite population correction.

    Returns a dict with
      mean     the estimated population mean per unit
      std_err  its standard error
    """
    y = np.asarray(y, dtype=float)
    cluster = np.asarray(cluster)
    labels = np.unique(cluster)
    n = len(labels)

    totals = np.array([y[cluster == label].sum() for label in labels])
    sizes = np.array([np.sum(cluster == label) for label in labels])
    mean = totals.sum() / sizes.sum()

    residuals = totals - mean * sizes
    correction = 1 - n / clusters_in_population
    variance = correction * n / (n - 1) * np.sum(residuals**2) / sizes.sum() ** 2
    return {"mean": mean, "std_err": np.sqrt(variance)}
