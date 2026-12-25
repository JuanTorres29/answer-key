"""Agreement between raters."""

import numpy as np


def icc_agreement(ratings):
    """Intraclass correlation for absolute agreement, two-way random effects.

    ratings  one row per subject and one column per rater, without missing values

    Case 2 of Shrout and Fleiss (1979): the same raters score every subject, and both
    subjects and raters are samples from larger populations.

    Returns a dict with
      single   ICC(2,1), the reliability of one rater
      average  ICC(2,k), the reliability of the mean of the k raters
    """
    x = np.asarray(ratings, dtype=float)
    n, k = x.shape
    grand_mean = x.mean()

    ss_subjects = k * np.sum((x.mean(axis=1) - grand_mean) ** 2)
    ss_raters = n * np.sum((x.mean(axis=0) - grand_mean) ** 2)
    ss_error = np.sum((x - grand_mean) ** 2) - ss_subjects - ss_raters

    ms_subjects = ss_subjects / (n - 1)
    ms_raters = ss_raters / (k - 1)
    ms_error = ss_error / ((n - 1) * (k - 1))

    between = ms_subjects - ms_error
    single = between / (ms_subjects + (k - 1) * ms_error + k * (ms_raters - ms_error) / n)
    average = between / (ms_subjects + (ms_raters - ms_error) / n)
    return {"single": single, "average": average}
