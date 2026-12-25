"""What well-known Python packages give on the published examples, with their default options.

    pip install -r requirements-packages.txt
    python -m bank.packages

A number that differs is not an error of the package: it follows another convention for the
same method. It is here because the name of the method does not say which one, and a test
written from memory does not either. For each package that differs we also give the option
that brings back the published number, and check that it does.
"""

import csv
import importlib.metadata
import pathlib
import warnings

import numpy as np
import pandas as pd

from .check import printed
from .entries import ENTRIES

REPORT = pathlib.Path(__file__).resolve().parent.parent / "results" / "packages.csv"


def _survival(time, event):
    return np.array(
        [(bool(e), t) for e, t in zip(event, time)], dtype=[("event", bool), ("time", float)]
    )


# ----- each function calls one package with what it cannot do without; `options` is for later


def km_statsmodels(time, event):
    from statsmodels.duration.survfunc import SurvfuncRight

    fit = SurvfuncRight(np.array(time, float), np.array(event))
    seen = np.isin(fit.surv_times, np.unique(np.array(time)[np.array(event) == 1]))
    return {"survival": fit.surv_prob[seen], "std_err": fit.surv_prob_se[seen]}


def km_lifelines(time, event):
    from lifelines import KaplanMeierFitter

    fit = KaplanMeierFitter().fit(time, event)
    at = np.unique(np.array(time)[np.array(event) == 1])
    return {"survival": fit.survival_function_.loc[at].to_numpy().ravel()}


def logrank_statsmodels(time, event, group):
    from statsmodels.duration.survfunc import survdiff

    statistic, _ = survdiff(np.array(time, float), np.array(event), np.array(group))
    return {"statistic": statistic}


def logrank_lifelines(time, event, group):
    from lifelines.statistics import multivariate_logrank_test

    return {"statistic": multivariate_logrank_test(time, group, event).test_statistic}


def logrank_sksurv(time, event, group):
    from sksurv.compare import compare_survival

    return {"statistic": compare_survival(_survival(time, event), np.array(group))[0]}


def cox_statsmodels(time, event, X, **options):
    from statsmodels.duration.hazard_regression import PHReg

    fit = PHReg(np.array(time, float), X, np.array(event), **options).fit()
    return {"coef": fit.params, "std_err": fit.bse}


def cox_lifelines(time, event, X):
    from lifelines import CoxPHFitter

    table = pd.DataFrame(X).add_prefix("x").assign(time=time, event=event)
    fit = CoxPHFitter().fit(table, "time", "event")
    return {
        "coef": fit.params_.to_numpy(), "std_err": fit.standard_errors_.to_numpy(),
        "lr_statistic": fit.log_likelihood_ratio_test().test_statistic,
    }


def cox_sksurv(time, event, X, **options):
    from sksurv.linear_model import CoxPHSurvivalAnalysis

    return {"coef": CoxPHSurvivalAnalysis(**options).fit(X, _survival(time, event)).coef_}


def meta_statsmodels(estimate, variance, **options):
    from statsmodels.stats.meta_analysis import combine_effects

    fit = combine_effects(np.array(estimate), np.array(variance), **options)
    return {
        "mean": fit.mean_effect_re, "std_err": fit.sd_eff_w_re, "tau2": fit.tau2, "q": fit.q,
        "i2": 100 * fit.i2,
    }


def mh_statsmodels(tables):
    from statsmodels.stats.contingency_tables import StratifiedTable

    fit = StratifiedTable([np.array(table, float) for table in tables])
    low, high = fit.oddsratio_pooled_confint()
    return {"odds_ratio": fit.oddsratio_pooled, "ci_low": low, "ci_high": high}


def _samplics(y, weight, **design):
    from samplics import TaylorEstimator
    from samplics.utils.types import PopParam

    fit = TaylorEstimator(PopParam.mean)
    fit.estimate(y=y, samp_weight=weight, **design)
    return {"mean": fit.point_est, "std_err": fit.stderror}


def stratified_samplics(y, stratum, stratum_size):
    n = {k: np.sum(stratum == k) for k in stratum_size}
    weight = np.array([stratum_size[k] / n[k] for k in stratum])
    fpc = {k: 1 - n[k] / size for k, size in stratum_size.items()}
    return _samplics(y, weight, stratum=stratum, psu=np.arange(len(y)), fpc=fpc)


def cluster_samplics(y, cluster, clusters_in_population):
    n = len(np.unique(cluster))
    fpc = 1 - n / clusters_in_population
    return _samplics(y, np.full(len(y), clusters_in_population / n), psu=cluster, fpc=fpc)


def _ols_statsmodels(y, X, **options):
    from statsmodels.api import OLS

    fit = OLS(y, X).fit(**options)
    return {"coef": fit.params, "std_err": fit.bse}


def _ols_linearmodels(y, X, **options):
    from linearmodels.iv import IV2SLS

    fit = IV2SLS(y, X, None, None).fit(**options)
    return {"coef": fit.params.to_numpy(), "std_err": fit.std_errors.to_numpy()}


def _ols_pyfixest(y, X, groups, ssc=None, **options):
    import pyfixest

    if ssc:
        options["ssc"] = pyfixest.ssc(**ssc)
    table = pd.DataFrame({"y": y, "x": X[:, 1], **groups})
    fit = pyfixest.feols("y ~ x", table, **options)
    return {"coef": fit.coef().to_numpy(), "std_err": fit.se().to_numpy()}


def cluster_statsmodels(y, X, cluster, **options):
    return _ols_statsmodels(y, X, cov_type="cluster", cov_kwds={"groups": cluster, **options})


def cluster_linearmodels(y, X, cluster, **options):
    clusters = cluster.astype(int)
    return _ols_linearmodels(y, X, cov_type="clustered", clusters=clusters, **options)


def cluster_pyfixest(y, X, cluster):
    return _ols_pyfixest(y, X, {"a": cluster}, vcov={"CRV1": "a"})


def two_way_statsmodels(y, X, first, second, **options):
    groups = np.column_stack([first, second]).astype(int)
    return _ols_statsmodels(y, X, cov_type="cluster", cov_kwds={"groups": groups, **options})


def two_way_linearmodels(y, X, first, second, **options):
    groups = np.column_stack([first, second]).astype(int)
    return _ols_linearmodels(y, X, cov_type="clustered", clusters=groups, **options)


def two_way_pyfixest(y, X, first, second, **options):
    return _ols_pyfixest(y, X, {"a": first, "b": second}, vcov={"CRV1": "a + b"}, **options)


def newey_statsmodels(y, X, lags, **options):
    return _ols_statsmodels(y, X, cov_type="HAC", cov_kwds={"maxlags": lags, **options})


def newey_linearmodels(y, X, lags, **options):
    return _ols_linearmodels(y, X, cov_type="kernel", bandwidth=lags, **options)


def mack_chainladder(triangle, **options):
    import chainladder as cl

    n = len(triangle)
    long = pd.DataFrame([
        {"origin": 2000 + i, "year": 2000 + i + k, "claims": triangle[i, k]}
        for i in range(n) for k in range(n - i)
    ])
    table = cl.Triangle(
        long, origin="origin", development="year", columns="claims", cumulative=True
    )
    fit = cl.MackChainladder().fit(cl.Development(**options).fit_transform(table))
    return {
        "reserve": np.nan_to_num(fit.ibnr_.to_frame().to_numpy(float).ravel()),
        "std_err": np.nan_to_num(fit.summary_.to_frame()["Mack Std Err"].to_numpy(float)),
        "total_std_err": float(np.ravel(fit.total_mack_std_err_)[0]),
    }


def bh_scipy(p_values):
    from scipy.stats import false_discovery_control

    return {"adjusted": false_discovery_control(p_values)}


def bh_statsmodels(p_values):
    from statsmodels.stats.multitest import multipletests

    return {"adjusted": multipletests(p_values, method="fdr_bh")[1]}


# Method, package and call; then, where the default differs, what it does and the option that
# gives the published number.
CALLS = [
    ("kaplan_meier", "statsmodels", km_statsmodels),
    ("kaplan_meier", "lifelines", km_lifelines),
    ("logrank_test", "statsmodels", logrank_statsmodels),
    ("logrank_test", "lifelines", logrank_lifelines),
    ("logrank_test", "scikit-survival", logrank_sksurv),
    ("cox_regression", "statsmodels", cox_statsmodels,
     "ties handled by Breslow's method, not by Efron's", {"ties": "efron"}),
    ("cox_regression", "lifelines", cox_lifelines),
    ("cox_regression", "scikit-survival", cox_sksurv,
     "ties handled by Breslow's method, not by Efron's", {"ties": "efron"}),
    ("random_effects", "statsmodels", meta_statsmodels,
     "variance between studies by Paule and Mandel, not by DerSimonian and Laird",
     {"method_re": "dl"}),
    ("mantel_haenszel", "statsmodels", mh_statsmodels),
    ("stratified_mean", "samplics", stratified_samplics),
    ("cluster_mean", "samplics", cluster_samplics),
    ("ols_cluster", "statsmodels", cluster_statsmodels),
    ("ols_cluster", "linearmodels", cluster_linearmodels,
     "no small-sample factor", {"debiased": True}),
    ("ols_cluster", "pyfixest", cluster_pyfixest),
    ("ols_two_way_cluster", "statsmodels", two_way_statsmodels),
    ("ols_two_way_cluster", "linearmodels", two_way_linearmodels,
     "no small-sample factor", {"debiased": True}),
    ("ols_two_way_cluster", "pyfixest", two_way_pyfixest,
     "one small-sample factor for the three parts, that of the grouping with fewer groups",
     {"ssc": {"G_df": "conventional"}}),
    ("newey_west", "statsmodels", newey_statsmodels,
     "no small-sample factor", {"use_correction": True}),
    ("newey_west", "linearmodels", newey_linearmodels,
     "no small-sample factor", {"debiased": True}),
    ("mack_chain_ladder", "chainladder", mack_chainladder,
     "last variance parameter extrapolated by log-linear regression, not by Mack's rule",
     {"sigma_interpolation": "mack"}),
    ("benjamini_hochberg", "scipy", bh_scipy),
    ("benjamini_hochberg", "statsmodels", bh_statsmodels),
]


def compare(method, call, **options):
    """The published number that the package is farthest from, or None if it gives them all.

    A difference below one in ten thousand is taken for rounding or for a loose stopping rule.
    """
    worst = None
    for example in ENTRIES[method].examples:
        got = call(*example.arguments(), **options)
        if example.pick:
            blank = dict.fromkeys(("mean", "std_err", "reserve", "total_std_err"), np.nan)
            got = example.pick({**blank, **got})
        for name, text in example.published.items():
            if name not in got:
                continue
            for value, one in zip(np.ravel(got[name]), [text] if isinstance(text, str) else text):
                number, slack = printed(one)
                gap = abs(value - number)
                if gap > max(slack, 1e-4 * abs(number)):
                    if worst is None or gap / abs(number) > worst[0]:
                        worst = (gap / abs(number), example.name, name, float(value), one)
    return worst


def main():
    rows = []
    for method, package, call, *known in CALLS:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            worst = compare(method, call)
            if bool(worst) != bool(known):
                raise SystemExit(f"{method}, {package}: this file says otherwise")
            if known and compare(method, call, **known[1]):
                raise SystemExit(f"{method}, {package}: that option is not enough")
        version = importlib.metadata.version(package)
        row = {"method": method, "package": package, "version": version, "agrees": int(not worst)}
        for name in ("example", "output", "default_gives", "published", "why", "option"):
            row[name] = ""
        if worst:
            _, row["example"], row["output"], value, row["published"] = worst
            row["default_gives"] = f"{value:.7g}"
            row["why"] = known[0]
            row["option"] = ", ".join(f"{k}={v!r}" for k, v in known[1].items())
        rows.append(row)
        said = "agrees"
        if worst:
            said = f"{row['output']} {row['default_gives']}, published {row['published']}"
        print(f"{method:20} {package:16} {version:8} {said}")
    REPORT.parent.mkdir(exist_ok=True)
    with open(REPORT, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
