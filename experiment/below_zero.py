"""How often the DerSimonian and Laird option of statsmodels goes below zero.

    pip install -r requirements-packages.txt
    python -m experiment.below_zero

This method takes the variance between studies from how much they differ. If they differ less
than chance alone would make them differ, the formula gives a negative number, and the method
puts 0 in its place. statsmodels 0.12 to 0.15.0 keep the negative number, and work out the error
of the mean with it.

Here the studies measure the same thing and only chance makes them differ, which is when it
happens most. `results/below_zero.csv` has a row for each number of studies:

    pooled      the meta-analyses that were made up
    wrong       those with a negative variance, and an error that is a number but not the right one
    too_small   of these, those in which it is smaller than the right one
    silent      of these too, those in which nothing warned
    nan         those with a negative variance, and an error that is nan
    median      the median of the wrong errors, over the right ones
    smallest    the smallest
"""

import csv
import pathlib
import warnings

import numpy as np
from statsmodels.stats.meta_analysis import combine_effects

from bank.check import load

REPORT = pathlib.Path(__file__).resolve().parent.parent / "results" / "below_zero.csv"
EACH = 1000
STUDIES = (5, 10, 15, 20, 25)


def pooled(rng, studies, right_answer):
    """Is the variance negative, was there a warning, and the error over the right one."""
    variance = rng.uniform(0.01, 0.1, studies)
    effect = rng.normal(0.3, np.sqrt(variance))
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        fit = combine_effects(effect, variance, method_re="dl")
        fit.summary_frame()
    right = right_answer(effect, variance)
    below = fit.tau2 < 0
    # below zero, the right answer is the one that statsmodels calls of the fixed effect
    got = (fit.mean_effect_fe, fit.sd_eff_w_fe) if below else (fit.mean_effect_re, fit.sd_eff_w_re)
    if not np.allclose(got, (right["mean"], right["std_err"])):
        raise SystemExit("this is something else")
    return below, bool(said), fit.sd_eff_w_re / right["std_err"]


def main():
    rng, right_answer, rows = np.random.default_rng(20261225), load("random_effects"), []
    for studies in STUDIES:
        found = [pooled(rng, studies, right_answer) for _ in range(EACH)]
        below, warned, ratio = (np.array(column) for column in zip(*found))
        wrong = below & np.isfinite(ratio)
        rows.append({
            "studies": studies, "pooled": EACH, "wrong": int(wrong.sum()),
            "too_small": int((ratio[wrong] < 1).sum()), "silent": int((wrong & ~warned).sum()),
            "nan": int((below & ~wrong).sum()),
            "median": f"{np.median(ratio[wrong]):.2f}", "smallest": f"{ratio[wrong].min():.2f}",
        })
        print(rows[-1])
    with open(REPORT, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
