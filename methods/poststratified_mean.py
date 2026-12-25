"""Population mean from a cluster survey adjusted to known totals."""

import numpy as np


def poststratified_mean(y, cluster, group, clusters_in_population, group_size):
    """Population mean per unit from a one-stage cluster sample, post-stratified.

    y                       value observed on each unit
    cluster                 label of the cluster each unit belongs to
    group                   post-stratum of each unit
    clusters_in_population  number of clusters in the population
    group_size              dict with the number of units of each post-stratum in the
                            population

    Clusters were drawn at random without replacement and every unit of a sampled
    cluster was observed. Units are weighted so that each post-stratum weighs what it
    weighs in the population. The variance comes from the linearised cluster totals, with
    residuals taken from the mean of the post-stratum and the finite population correction.

    Returns a dict with
      mean     the estimated population mean per unit
      std_err  its standard error
    """
    y = np.asarray(y, dtype=float)
    cluster = np.asarray(cluster)
    group = np.asarray(group)
    population = sum(group_size.values())

    mean = 0.0
    residuals = np.zeros(len(y))
    for label, size in group_size.items():
        rows = group == label
        group_mean = y[rows].mean()
        mean += size / population * group_mean
        residuals[rows] = size / population * (y[rows] - group_mean) / rows.sum()

    labels = np.unique(cluster)
    n = len(labels)
    totals = np.array([residuals[cluster == label].sum() for label in labels])
    correction = 1 - n / clusters_in_population
    variance = correction * n / (n - 1) * np.sum(totals**2)
    return {"mean": mean, "std_err": np.sqrt(variance)}
