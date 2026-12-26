"""Calls packages of PyPI as their users would. Each one runs in a place of its own: see run.sh.

    python calls.py --list                     the packages
    python calls.py pingouin inputs.json       a line of JSON for each of its methods

It imports nothing of this repository, so that a package brings only what it asks for.
"""

import importlib
import importlib.metadata
import importlib.util
import json
import math
import pathlib
import sys
import types
import warnings

import numpy as np

CALLS = {}
Z = 1.959963984540054


def of(package, method):
    def keep(function):
        CALLS.setdefault(package, []).append((method, function))
        return function
    return keep


def codes(labels):
    """The groups as 0, 1, 2..."""
    return np.unique(labels, return_inverse=True)[1]


def table(rows, **columns):
    """A table of pandas with a row for each cell of a matrix."""
    import pandas as pd
    first, second = np.indices(np.shape(rows))
    return pd.DataFrame({
        "row": first.ravel(), "column": second.ravel(), "value": np.ravel(rows).astype(float),
        **{name: np.ravel(values).astype(float) for name, values in columns.items()},
    })


def covariates(X):
    return [f"x{i}" for i in range(X.shape[1])]


# --------------------------------------------------------------------------- insurance


@of("actuarcredibility", "buhlmann_straub")
def _(ratio, weight):
    from actuarcredibility import BuhlmannStraubModel
    model = BuhlmannStraubModel()
    model.fit(table(ratio, weight=weight), group_col="row", observation_col="value",
              weight_col="weight")
    return {"within": model._v, "between": model._a, "collective": model._mu}


@of("actuarial-science-ai999x", "buhlmann_straub")
def _(ratio, weight):
    import actuarial_science_ai999x as package
    got = package.solve("act_buhlmann_straub", {
        "X": ratio.astype(float).tolist(), "m": weight.astype(float).tolist()}).values
    return {"within": got["EPV"], "between": got["VHM"], "collective": got["mean"],
            "credibility": got["Z"], "premium": got["premiums"]}


@of("actuarial-science-ai999x", "mack_chain_ladder")
def _(triangle):
    import actuarial_science_ai999x as package
    got = package.solve("act_mack_standard_error", {"T": np.nan_to_num(triangle).tolist()}).values
    return {"std_err": got["se"], "total_std_err": got["total_se"]}


@of("actuarial-science-ai999x", "kaplan_meier")
def _(time, event):
    import actuarial_science_ai999x as package
    at = np.unique(time[event == 1])
    data = {"times": time.astype(float).tolist(), "events": event.astype(float).tolist()}
    return {"time": at, "survival": [
        package.solve("act_kaplan_meier", {**data, "t": float(t)}).values["S"] for t in at]}


@of("actuarialpy", "buhlmann_straub")
def _(ratio, weight):
    from actuarialpy.credibility import BuhlmannStraub
    model = BuhlmannStraub.fit(ratio.astype(float), weight.astype(float))
    return {"within": model.epv, "between": model.vhm, "collective": model.overall_mean}


def straub(module):
    def call(ratio, weight):
        import polars as pl
        model = importlib.import_module(module).BuhlmannStraub()
        model.fit(pl.from_pandas(table(ratio, weight=weight)), group_col="row", period_col="column",
                  loss_col="value", weight_col="weight")
        return {"within": model.v_hat_, "between": model.a_hat_, "collective": model.mu_hat_}
    return call


of("credibility", "buhlmann_straub")(straub("credibility"))
of("insurance-credibility", "buhlmann_straub")(straub("insurance_credibility"))


@of("pystatsinsurance", "mack_chain_ladder")
def _(triangle):
    from pystatsinsurance.reserving import chain_ladder
    return {"reserve": chain_ladder(triangle).reserves}


@of("trikit", "mack_chain_ladder")
def _(triangle):
    from trikit import totri
    cells = table(triangle).dropna().rename(columns={"row": "origin", "column": "dev"})
    cells["origin"], cells["dev"] = cells["origin"] + 2001, cells["dev"] + 1
    got = totri(cells, tri_type="cum", data_format="cum", data_shape="tabular").mack_cl().summary
    return {"reserve": got["reserve"][:-1], "std_err": got["std_error"][:-1],
            "total_std_err": got["std_error"].iloc[-1]}


# --------------------------------------------------------------------------- agreement


@of("pingouin", "icc_agreement")
def _(ratings):
    import pingouin
    got = pingouin.intraclass_corr(table(ratings), targets="row", raters="column", ratings="value")
    got = got.set_index("Type")["ICC"]
    return {"single": got["ICC(A,1)"], "average": got["ICC(A,k)"], "one_way": got["ICC(1,1)"],
            "consistency": got["ICC(C,1)"]}


@of("pyirr", "icc_agreement")
def _(ratings):
    from pyirr import intraclass_correlation
    return {unit: intraclass_correlation(
        ratings.astype(float), model="twoway", mtype="agreement", unit=unit).value
        for unit in ("single", "average")}


@of("rater-agreement", "icc_agreement")
def _(ratings):
    from raters.icc import icc
    return {"single": icc(ratings.astype(float), "2,1")}


@of("reliability-lab", "icc_agreement")
def _(ratings):
    from reliability_lab.metrics.icc import compute_icc
    long = table(ratings)
    return {unit: compute_icc(
        long["row"].to_numpy(), long["column"].to_numpy(), long["value"].to_numpy(),
        ratings.shape[1], model="two_way_random", agreement="agreement", unit=unit).icc
        for unit in ("single", "average")}


@of("polars-statistics", "icc_agreement")
def _(ratings):
    import polars as pl
    import polars_statistics as ps
    names = covariates(ratings)
    data = pl.DataFrame({name: ratings[:, i].astype(float) for i, name in enumerate(names)})
    return {output: data.select(ps.icc(*names, icc_type=kind).alias("got"))["got"][0]["icc"]
            for output, kind in (("single", "icc2"), ("average", "icc2k"))}


@of("nipype", "icc_agreement")
def _(ratings):
    from nipype.algorithms.icc import ICC_rep_anova
    consistency, _, _, f_raters, *_ = ICC_rep_anova(ratings.astype(float))
    return {"consistency": consistency, "f_raters": f_raters}


@of("nltools", "icc_agreement")
def _(ratings):
    from nltools.data import Brain_Data
    images = types.SimpleNamespace(data=ratings.astype(float).T)
    return {"single": Brain_Data.icc(images), "consistency": Brain_Data.icc(images, icc_type="icc3")}


@of("rapidtide", "icc_agreement")
def _(ratings):
    from rapidtide.stats import fast_ICC_rep_anova        # the one behind the program calcicc
    consistency, _, _, f_raters, *_ = fast_ICC_rep_anova(ratings.astype(float))
    return {"consistency": consistency, "f_raters": f_raters}


@of("WORC", "icc_agreement")
def _(ratings):
    # the whole package asks for versions that no longer install together: this is one file of it
    path = importlib.metadata.distribution("WORC").locate_file("WORC/classification/metrics.py")
    spec = importlib.util.spec_from_file_location("metrics", path)
    metrics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    return {"single": metrics.ICC_anova(ratings.astype(float))}


# ---------------------------------------------------------------------- many comparisons


@of("scikit-posthocs", "benjamini_hochberg")
def _(p):
    from scikit_posthocs import _adjustment
    return {"adjusted": _adjustment.adjust_pvalues(p, method="fdr_bh")}


@of("statslibx", "benjamini_hochberg")
def _(p):
    from statslibx.inferential import adjust_pvalues
    return {"adjusted": adjust_pvalues(p, method="bh")}


@of("pystatistics", "benjamini_hochberg")
def _(p):
    from pystatistics.hypothesis import p_adjust
    return {"adjusted": p_adjust(p, method="BH")}


@of("polars-statistics", "benjamini_hochberg")
def _(p):
    import polars as pl
    import polars_statistics as ps
    got = pl.DataFrame({"p": p}).select(ps.p_adjust("p", method="bh").alias("got"))["got"]
    return {"adjusted": got.to_list()}


@of("pingouin", "benjamini_hochberg")
def _(p):
    import pingouin
    return {"adjusted": pingouin.multicomp(p, method="fdr_bh")[1]}


@of("gseapy", "benjamini_hochberg")
def _(p):
    from gseapy.stats import multiple_testing_correction
    return {"adjusted": multiple_testing_correction(p, method="benjamini-hochberg")[0]}


@of("mne", "benjamini_hochberg")
def _(p):
    from mne.stats import fdr_correction
    return {"adjusted": fdr_correction(p)[1]}


# --------------------------------------------------------------------------- survival


@of("credit-survival", "kaplan_meier")
def _(time, event):
    from credit_surv.models import KaplanMeier
    model = KaplanMeier().fit(time.astype(float), event)
    return {"time": model.timeline_, "survival": model.survival_}


@of("credit-survival", "cox_regression")
def _(time, event, X):
    import pandas as pd
    from credit_surv.models import CoxModel
    data = pd.DataFrame(X, columns=covariates(X)).assign(duration=time.astype(float), event=event)
    model = CoxModel()
    model.fit(data, covariates(X))
    return {"coef": model.beta_, "std_err": np.sqrt(np.diag(model.variance_matrix_))}


def polars(time, event, group=None, X=np.empty((0, 0))):
    import polars as pl
    data = {"time": time.astype(float), "event": event}
    if group is not None:
        data["group"] = group.astype(str)
    return pl.DataFrame({**data, **{name: X[:, i] for i, name in enumerate(covariates(X))}})


@of("polars-statistics", "kaplan_meier")
def _(time, event):
    import polars_statistics as ps
    got = polars(time, event).select(ps.kaplan_meier("time", "event").alias("got"))["got"][0]
    return {name: got[name] for name in ("time", "survival", "std_err")}


@of("polars-statistics", "logrank_test")
def _(time, event, group):
    import polars_statistics as ps
    got = polars(time, event, group).select(ps.log_rank("time", "event", "group").alias("got"))
    return {name: got["got"][0][name] for name in ("statistic", "p_value")}


@of("polars-statistics", "cox_regression")
def _(time, event, X):
    import polars_statistics as ps
    data = polars(time, event, X=X)
    got = data.select(ps.coxph("time", "event", *covariates(X)).alias("got"))["got"][0]
    return {"coef": got["coefficients"], "std_err": got["std_errors"]}


@of("pystatistics", "kaplan_meier")
def _(time, event):
    from pystatistics.survival import kaplan_meier
    got = kaplan_meier(time.astype(float), event)
    return {"time": got.time, "survival": got.survival, "std_err": got.se}


@of("pystatistics", "logrank_test")
def _(time, event, group):
    from pystatistics.survival import survdiff
    got = survdiff(time.astype(float), event, codes(group))
    return {"statistic": got.statistic, "p_value": got.p_value}


@of("pystatistics", "cox_regression")
def _(time, event, X):
    from pystatistics.survival import coxph
    got = coxph(time.astype(float), event, X)
    return {"coef": got.coefficients, "std_err": got.standard_errors}


@of("survival", "kaplan_meier")
def _(time, event):
    from survival import _survival
    got = _survival.survfitkm(time.astype(float), event)
    got = got[0] if isinstance(got, list) else got
    survival = np.asarray(got.surv)
    return {"time": got.time, "survival": survival, "std_err": np.asarray(got.std_err) * survival}


@of("survival", "logrank_test")
def _(time, event, group):
    from survival import _survival
    got = _survival.survdiff(time.astype(float), event, codes(group))
    return {"statistic": got.chisq, "p_value": got.pvalue}


@of("survival", "cox_regression")
def _(time, event, X):
    from survival import _survival
    got = _survival.coxph_fit(time.astype(float), event, X)
    return {"coef": got.coefficients, "std_err": np.sqrt(np.diag(got.var))}


@of("SurvivalEVAL", "kaplan_meier")
def _(time, event):
    from SurvivalEVAL.nonparametric_estimator.single_event.kaplan_meier import KaplanMeier
    got = KaplanMeier(time.astype(float), event)
    return {"time": got.survival_times, "survival": got.survival_probabilities,
            "std_err": np.sqrt(got.predict_variance(got.survival_times))}


@of("survivalgpu", "cox_regression")
def _(time, event, X):
    from survivalgpu.coxph import coxph_numpy
    stop = codes(time) + 1                                      # it asks for whole times
    got = coxph_numpy(x=X, start=np.zeros_like(stop), stop=stop, deaths=event, device="cpu")
    return {"coef": got["coef"], "std_err": got["std"]}


@of("survivalpredict", "kaplan_meier")
def _(time, event):
    from survivalpredict._nonparametric import get_kaplan_meier_survival_curve
    times, place = np.unique(time, return_inverse=True)         # it asks for whole times
    survival = get_kaplan_meier_survival_curve(event == 1, place + 1, len(times), False)
    return {"time": times, "survival": survival}


@of("survivalpredict", "cox_regression")
def _(time, event, X):
    from survivalpredict.estimators import CoxProportionalHazard
    model = CoxProportionalHazard(ties="efron", tol=1e-12, max_iter=200)
    model.fit(X, codes(time) + 1, event == 1)
    return {"coef": model.coef_}


@of("survivors", "kaplan_meier")
def _(time, event):
    from survivors.external.nonparametric import KaplanMeier
    model = KaplanMeier()
    model.fit(time.astype(float), event)
    return {"time": model.timeline, "survival": np.asarray(model.survival_function)[1:]}


@of("survivors", "logrank_test")
def _(time, event, group):
    from survivors.criteria import logrank
    first = codes(group) == 0
    time = time.astype(float)
    return {"statistic": logrank(time[first], time[~first], event[first], event[~first])}


@of("torchsurv", "kaplan_meier")
def _(time, event):
    import torch
    from torchsurv.stats.kaplan_meier import KaplanMeierEstimator
    model = KaplanMeierEstimator()
    model(torch.tensor(event == 1), torch.tensor(time.astype(float)))
    return {"time": model.time.numpy(), "survival": model.km_est.numpy()}


@of("torchsurv", "cox_regression")
def _(time, event, X):
    import torch
    from scipy.optimize import minimize
    from torchsurv.loss.cox import neg_partial_log_likelihood
    event, time, X = torch.tensor(event == 1), torch.tensor(time.astype(float)), torch.tensor(X)

    def loss(beta):
        return neg_partial_log_likelihood(
            X @ beta, event, time, ties_method="efron", reduction="sum")

    def with_slope(beta):
        beta = torch.tensor(beta, requires_grad=True)
        value = loss(beta)
        value.backward()
        return float(value.detach()), beta.grad.numpy()

    beta = minimize(with_slope, np.zeros(X.shape[1]), jac=True, method="BFGS",
                    options={"gtol": 1e-9}).x
    curvature = torch.autograd.functional.hessian(loss, torch.tensor(beta)).numpy()
    return {"coef": beta, "std_err": np.sqrt(np.diag(np.linalg.inv(curvature)))}


@of("kaplanmeier", "logrank_test")
def _(time, event, group):
    import kaplanmeier
    got = kaplanmeier.fit(time.astype(float), event, group)
    return {"statistic": got["logrank_Z"], "p_value": got["logrank_P"]}


# --------------------------------------------------------------------------- pooled studies


@of("PyMARE", "random_effects")
def _(estimate, variance):
    from pymare.estimators import DerSimonianLaird
    one = np.ones((len(estimate), 1))
    got = DerSimonianLaird().fit(y=estimate[:, None], v=variance[:, None], X=one).params_
    return {"mean": got["fe_params"], "std_err": np.sqrt(got["inv_cov"]), "tau2": got["tau2"]}


@of("PyMetaAnalysis", "random_effects")
def _(estimate, variance):
    from meta_analyze import meta_analysis
    got = meta_analysis(effect=estimate, variance=variance, tau2_method="DL")
    return {"mean": got.estimate, "std_err": got.standard_error, "tau2": got.tau2}


@of("PyMetaAnalysis", "mantel_haenszel")
def _(tables):
    from meta_analyze.estimators.mantel_haenszel import fit_mantel_haenszel
    cells = tables.reshape(-1, 4).T.astype(float)
    got = fit_mantel_haenszel(*cells, measure="OR", confidence_level=0.95)
    return {"odds_ratio": math.exp(got.estimate), "log_std_err": got.standard_error,
            "ci_low": math.exp(got.ci_low), "ci_high": math.exp(got.ci_high)}


@of("pystatsbio", "random_effects")
def _(estimate, variance):
    from pystatsbio.meta import rma
    got = rma(estimate, variance, method="DL")
    return {"mean": got.estimate, "std_err": got.se, "tau2": got.tau2}


@of("pystatsbio", "mantel_haenszel")
def _(tables):
    from pystatsbio.epi import mantel_haenszel
    got = mantel_haenszel(tables.astype(float)).pooled_estimate
    return {"odds_ratio": got.estimate, "ci_low": got.ci_lower, "ci_high": got.ci_upper}


@of("meta-analysis-calculator-cli", "random_effects")
def _(estimate, variance):
    from meta_calc.effects import StudyEffect
    from meta_calc.pooling import pool
    got = pool([StudyEffect(str(i), float(e), math.sqrt(v), "MD")
                for i, (e, v) in enumerate(zip(estimate, variance))], model="dl")
    return {"mean": got.effect, "std_err": got.se, "tau2": got.tau2}


@of("meta-analysis-calculator-cli", "mantel_haenszel")
def _(tables):
    from meta_calc.effects import StudyEffect
    from meta_calc.pooling import pool
    studies = []
    for i, (a, b, c, d) in enumerate(tables.reshape(-1, 4).tolist()):
        some = [max(x, 0.5) for x in (a, b, c, d)]              # only the counts matter here
        studies.append(StudyEffect(
            str(i), math.log(some[0] * some[3] / (some[1] * some[2])),
            math.sqrt(sum(1 / x for x in some)), "OR", e1=a, n1=a + b, e2=c, n2=c + d))
    got = pool(studies, model="mh")
    return {"odds_ratio": math.exp(got.effect), "log_std_err": got.se,
            "ci_low": math.exp(got.ci_low), "ci_high": math.exp(got.ci_high)}


@of("PythonMeta", "mantel_haenszel")
def _(tables):
    import PythonMeta
    meta = PythonMeta.Meta()
    meta.datatype, meta.models, meta.algorithm, meta.effect = "CATE", "Fixed", "MH", "OR"
    studies = [[a, a + b, c, c + d, f"study {i}"]
               for i, (a, b, c, d) in enumerate(tables.reshape(-1, 4).tolist())]
    got = meta.meta(studies)[0]
    return {"odds_ratio": got[1], "ci_low": got[3], "ci_high": got[4]}


# -------------------------------------------------------------------------- regression


def slopes(y, X, **groups):
    """A table with y, the covariates that are not the constant, and the groups."""
    import pandas as pd
    names = ["const" if np.ptp(X[:, i]) == 0 else f"x{i}" for i in range(X.shape[1])]
    data = {name: X[:, i] for i, name in enumerate(names) if name != "const"}
    return names, pd.DataFrame({"y": y, **data, **{k: codes(v) for k, v in groups.items()}})


@of("econometricsmodels", "ols_cluster")
def _(y, X, cluster):
    import polars as pl
    from econometricsmodels import OLS, OLSOptions
    names, data = slopes(y, X, g=cluster)
    got = OLS(pl.from_pandas(data), y="y", x=[name for name in names if name != "const"],
              options=OLSOptions(cov_type="cluster", cluster="g")).fit()
    return {"coef": [got.params[name] for name in names],
            "std_err": [got.std_errors[name] for name in names]}


def fixed_effect(y, X, *groups):
    from fixedeffect.fe import fixedeffect
    names, data = slopes(y, X, **{f"g{i}": group for i, group in enumerate(groups)})
    got = fixedeffect(
        data_df=data, dependent=["y"], exog_x=[name for name in names if name != "const"],
        category=[], cluster=[f"g{i}" for i in range(len(groups))], no_print=True).fit()
    return {"coef": [got.params[name] for name in names],
            "std_err": [got.bse[name] for name in names]}


of("FixedEffectModel", "ols_cluster")(fixed_effect)
of("FixedEffectModel", "ols_two_way_cluster")(fixed_effect)


@of("econtools", "ols_cluster")
def _(y, X, cluster):
    from econtools.metrics import reg
    names, data = slopes(y, X, g=cluster)
    data["const"] = 1.0
    got = reg(data, "y", names, vce_type="cluster", cluster="g")
    return {"coef": got.beta[names], "std_err": got.se[names]}


# ----------------------------------------------------------------------------- surveys


def survey(y, groups, size, **design):
    """The mean of a sample whose weight and population size are the same within each group."""
    import polars as pl
    import svy
    sampled = np.unique(groups, return_counts=True)
    data = pl.DataFrame({"y": y, "group": groups.astype(str), **size(dict(zip(*sampled)))})
    got = svy.Sample(data, svy.Design(wgt="weight", pop_size="size", **design)).estimation.mean("y")
    return {"mean": got.estimates[0].est, "std_err": got.estimates[0].se}


@of("svy", "stratified_mean")
def _(y, stratum, stratum_size):
    return survey(y, stratum, lambda sampled: {
        "weight": [stratum_size[k] / sampled[k] for k in stratum],
        "size": [float(stratum_size[k]) for k in stratum]}, stratum="group")


@of("svy", "cluster_mean")
def _(y, cluster, clusters_in_population):
    return survey(y, cluster, lambda sampled: {
        "weight": np.full(len(y), clusters_in_population / len(sampled)),
        "size": np.full(len(y), float(clusters_in_population))}, psu="group")


# ------------------------------------------------------------------------------------


def array(value):
    if isinstance(value, (dict, int)):
        return value
    value = np.array(value)
    return value.astype(float) if value.dtype == object else value      # a triangle has holes


def plain(value):
    """A list of numbers, with nothing where there is no number."""
    return [float(v) if np.isfinite(v) else None for v in np.ravel(np.asarray(value, float))]


def main(package, path):
    warnings.filterwarnings("ignore")
    inputs = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    for method, function in CALLS[package]:
        out = []
        for given in inputs[method]:
            try:
                got = function(*map(array, given.values()))
                out.append({name: plain(value) for name, value in got.items()})
            except Exception as error:
                out.append({"failed": f"{type(error).__name__}: {error}"[:300]})
        print(json.dumps({
            "language": "Python", "package": package, "method": method, "out": out,
            "version": importlib.metadata.version(package),
        }), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--list":
        print("\n".join(CALLS))
    else:
        main(*sys.argv[1:])
