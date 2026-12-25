"""Compares `methods/` with other people's programs on random data.

    python -m bank.cross_check

The bank is what decides; this only says whether lifelines, statsmodels and scipy, where
they have the same method with the same conventions, agree with it.
"""

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test as lifelines_logrank
from scipy.stats import false_discovery_control
from statsmodels.api import OLS
from statsmodels.stats.contingency_tables import StratifiedTable
from statsmodels.stats.meta_analysis import combine_effects

from .__main__ import METHODS, load
from .entries import ENTRIES


def kaplan_meier(time, event):
    fit = KaplanMeierFitter().fit(time, event)
    at = np.unique(time[event == 1])
    greenwood = fit._cumulative_sq_.loc[at].to_numpy().ravel()
    curve = fit.survival_function_.loc[at].to_numpy().ravel()
    error = np.where(curve > 0, curve * np.sqrt(greenwood), np.nan)
    return {"survival": curve, "std_err": error}


def logrank_test(time, event, group):
    first = group == np.unique(group)[0]
    test = lifelines_logrank(time[first], time[~first], event[first], event[~first])
    return {"statistic": test.test_statistic, "p_value": test.p_value}


def cox_regression(time, event, X):
    # lifelines stops a little before the maximum: the largest difference is about 1e-5
    table = pd.DataFrame(X).add_prefix("x").assign(time=time, event=event)
    options = {"precision": 1e-12, "r_precision": 1e-14}
    fit = CoxPHFitter().fit(table, "time", "event", fit_options=options)
    return {
        "coef": fit.params_.to_numpy(), "std_err": fit.standard_errors_.to_numpy(),
        "lr_statistic": fit.log_likelihood_ratio_test().test_statistic,
    }


def random_effects(estimate, variance):
    # statsmodels 0.15.0 lets the variance between studies go below zero when the studies
    # are alike. Building this bank is how we ran into it; it had been reported in October
    # 2026 (issue 10520) and is fixed for the next release. Those data sets are left out.
    with np.errstate(invalid="ignore"):
        fit = combine_effects(estimate, variance, method_re="dl")
    if fit.tau2 < 0:
        return None
    return {"mean": fit.mean_effect_re, "std_err": fit.sd_eff_w_re, "tau2": fit.tau2, "q": fit.q}


def mantel_haenszel(tables):
    fit = StratifiedTable([np.asarray(table, dtype=float) for table in tables])
    low, high = fit.oddsratio_pooled_confint()
    return {
        "odds_ratio": fit.oddsratio_pooled, "log_std_err": fit.logodds_pooled_se,
        "ci_low": low, "ci_high": high,
    }


def ols_cluster(y, X, cluster):
    fit = OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": cluster})
    return {"coef": fit.params, "std_err": fit.bse}


def ols_two_way_cluster(y, X, first, second):
    groups = np.column_stack([first, second])
    fit = OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups})
    return {"coef": fit.params, "std_err": fit.bse}


def newey_west(y, X, lags):
    fit = OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True})
    return {"coef": fit.params, "std_err": fit.bse}


def benjamini_hochberg(p_values):
    return {"adjusted": false_discovery_control(p_values)}


OTHERS = [
    kaplan_meier, logrank_test, cox_regression, random_effects, mantel_haenszel, ols_cluster,
    ols_two_way_cluster, newey_west, benjamini_hochberg,
]


def main(repeats=200):
    for other in OTHERS:
        name = other.__name__
        ours, rng = load(name, METHODS / f"{name}.py"), np.random.default_rng(7)
        worst, left_out = 0.0, 0
        for _ in range(repeats):
            arguments = ENTRIES[name].sample(rng)
            got, their = ours(*arguments), other(*arguments)
            if their is None:
                left_out += 1
                continue
            for output, value in their.items():
                a, b = np.ravel(got[output]), np.ravel(value)
                keep = ~(np.isnan(a) & np.isnan(b))
                gap = np.abs(a - b)[keep] / np.maximum(np.abs(b[keep]), 1e-9)
                worst = max(worst, float(gap.max(initial=0)))
        note = f" ({left_out} left out, see the code)" if left_out else ""
        print(f"{name:20} largest relative difference in {repeats} data sets: {worst:.1e}{note}")


if __name__ == "__main__":
    main()
