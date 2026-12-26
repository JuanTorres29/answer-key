"""Runs small packages against the answer key: python field.py <package>. Prints one JSON line per method."""
import json
import math
import sys
import traceback
import warnings

import numpy as np

sys.path.insert(0, ".")
from bank.check import against_examples, against_laws, call, completed, convention_of, load  # noqa: E402
from bank.entries import ENTRIES  # noqa: E402

warnings.filterwarnings("ignore")
TODO = {}


def of(package, method, *only):
    def keep(function):
        TODO.setdefault(package, []).append((method, function, only))
        return function
    return keep


def f(x):
    return np.asarray(x, dtype=float)


def deaths(time, event):
    return np.unique(f(time)[np.asarray(event) == 1])


def step(times, values, at, before=1.0):
    """The value of a step function at each point."""
    times, values = f(times), f(values)
    order = np.argsort(times, kind="stable")
    times, values = times[order], values[order]
    where = np.searchsorted(times, f(at), side="right") - 1
    return np.where(where >= 0, values[np.maximum(where, 0)], before)


def long(ratio, weight):
    import pandas as pd
    g, t = np.indices(np.shape(ratio))
    return pd.DataFrame({"g": g.ravel(), "t": t.ravel(), "x": np.ravel(ratio), "w": np.ravel(weight)}).astype({"x": float, "w": float})


# ----- credibility
@of("actuarcredibility", "buhlmann_straub", "within", "between", "collective")
def _(ratio, weight):
    from actuarcredibility import BuhlmannStraubModel
    m = BuhlmannStraubModel()
    m.fit(long(ratio, weight), group_col="g", observation_col="x", weight_col="w")
    return {"within": m._v, "between": m._a, "collective": m._mu}


@of("actuarial-science-ai999x", "buhlmann_straub", "within", "between")
def _(ratio, weight):
    import actuarial_science_ai999x as a
    r = answer(a.solve("act_buhlmann_straub", {"X": f(ratio).tolist(), "m": f(weight).tolist()}))
    show("ai999x straub", r)
    return {"within": r["EPV"], "between": r["VHM"]}


@of("actuarialpy", "buhlmann_straub", "within", "between", "collective")
def _(ratio, weight):
    from actuarialpy.credibility import BuhlmannStraub
    m = BuhlmannStraub.fit(f(ratio), f(weight))
    return {"within": m.epv, "between": m.vhm, "collective": m.overall_mean}


def straub_burning(module):
    def one(ratio, weight):
        import importlib
        import polars as pl
        d = pl.from_pandas(long(ratio, weight))
        m = importlib.import_module(module).BuhlmannStraub()
        m.fit(d, group_col="g", period_col="t", loss_col="x", weight_col="w")
        return {"within": m.v_hat_, "between": m.a_hat_, "collective": m.mu_hat_}
    return one


of("credibility", "buhlmann_straub", "within", "between", "collective")(straub_burning("credibility"))
of("insurance-credibility", "buhlmann_straub", "within", "between", "collective")(straub_burning("insurance_credibility"))


# ----- reserves
@of("actuarial-science-ai999x", "mack_chain_ladder", "std_err", "total_std_err")
def _(triangle):
    import actuarial_science_ai999x as a
    r = answer(a.solve("act_mack_standard_error", {"T": np.nan_to_num(f(triangle)).tolist()}))
    show("ai999x mack", r)
    return {"std_err": f(r["se"]), "total_std_err": r["total_se"]}


@of("pystatsinsurance", "mack_chain_ladder", "reserve")
def _(triangle):
    from pystatsinsurance.reserving import chain_ladder
    return {"reserve": f(chain_ladder(f(triangle)).reserves)}


# ----- agreement
@of("pingouin", "icc_agreement", "single", "average")
def _(ratings):
    import pandas as pd
    import pingouin as pg
    x = f(ratings)
    s, r = np.indices(x.shape)
    d = pd.DataFrame({"s": s.ravel(), "r": r.ravel(), "y": x.ravel()})
    t = pg.intraclass_corr(d, targets="s", raters="r", ratings="y")
    show("pingouin", t.iloc[:, :3].to_string())
    t = t.set_index("Type")["ICC"]
    return {"single": t.get("ICC(A,1)", t.get("ICC2")), "average": t.get("ICC(A,k)", t.get("ICC2k"))}


@of("pyirr", "icc_agreement", "single", "average")
def _(ratings):
    from pyirr import intraclass_correlation as g
    return {"single": g(f(ratings), model="twoway", mtype="agreement", unit="single").value,
            "average": g(f(ratings), model="twoway", mtype="agreement", unit="average").value}


@of("rater-agreement", "icc_agreement", "single")
def _(ratings):
    from raters.icc import icc
    return {"single": icc(f(ratings), "2,1")}


@of("reliability-lab", "icc_agreement", "single", "average")
def _(ratings):
    from reliability_lab.metrics.icc import compute_icc
    x = f(ratings)
    u, c = np.indices(x.shape)
    out = {}
    for unit in ("single", "average"):
        r = compute_icc(u.ravel(), c.ravel(), x.ravel(), x.shape[1], model="two_way_random", agreement="agreement", unit=unit)
        show("reliability-lab", r)
        out[unit] = next(getattr(r, k) for k in ("icc", "estimate", "value", "point") if hasattr(r, k))
    return out


@of("polars-statistics", "icc_agreement", "single", "average")
def _(ratings):
    import polars as pl
    import polars_statistics as ps
    x = f(ratings)
    names = [f"r{i}" for i in range(x.shape[1])]
    d = pl.DataFrame({n: x[:, i] for i, n in enumerate(names)})
    return {"single": d.select(ps.icc(*names, icc_type="icc2").alias("i"))["i"][0]["icc"],
            "average": d.select(ps.icc(*names, icc_type="icc2k").alias("i"))["i"][0]["icc"]}


# ----- many tests
def adjusted(package):
    def one(p):
        p = f(p)
        if package == "scikit-posthocs":
            from scikit_posthocs import _adjustment
            return {"adjusted": _adjustment.adjust_pvalues(p, method="fdr_bh")}
        if package == "statslibx":
            from statslibx.inferential import adjust_pvalues
            return {"adjusted": adjust_pvalues(p, method="bh")}
        if package == "pystatistics":
            from pystatistics.hypothesis import p_adjust
            return {"adjusted": p_adjust(p, method="BH")}
        if package == "polars-statistics":
            import polars as pl
            import polars_statistics as ps
            r = pl.DataFrame({"p": p}).select(ps.p_adjust("p", method="bh").alias("a"))["a"]
            show("polars p_adjust", r.dtype)
            return {"adjusted": f(r.to_list() if r.dtype != pl.List(pl.Float64) else r[0].to_list())}
        if package == "pingouin":
            import pingouin as pg
            return {"adjusted": pg.multicomp(p, method="fdr_bh")[1]}
    return one


for name in ("scikit-posthocs", "statslibx", "pystatistics", "polars-statistics", "pingouin"):
    of(name, "benjamini_hochberg", "adjusted")(adjusted(name))


# ----- survival
@of("credit-survival", "kaplan_meier", "survival")
def _(time, event):
    from credit_surv.models import KaplanMeier
    m = KaplanMeier().fit(f(time), np.asarray(event))
    return {"survival": step(m.timeline_, m.survival_, deaths(time, event))}


@of("credit-survival", "cox_regression", "coef", "std_err")
def _(time, event, X):
    import inspect
    import pandas as pd
    from credit_surv.models import CoxModel
    X = f(X)
    names = [f"x{i}" for i in range(X.shape[1])]
    d = pd.DataFrame(X, columns=names)
    show("CoxModel", str(inspect.signature(CoxModel.__init__)))
    m = CoxModel(duration_col="time", event_col="event") if "duration_col" in str(inspect.signature(CoxModel.__init__)) else CoxModel()
    d["time"], d["event"], d["duration"] = f(time), np.asarray(event).astype(int), f(time)
    m.fit(d, names)
    return {"coef": f(m.beta_), "std_err": np.sqrt(np.diag(m.variance_matrix_))}


@of("polars-statistics", "kaplan_meier", "survival", "std_err")
def _(time, event):
    import polars as pl
    import polars_statistics as ps
    r = pl.DataFrame({"t": f(time), "e": np.asarray(event).astype(int)}).select(ps.kaplan_meier("t", "e").alias("k"))["k"][0]
    at = deaths(time, event)
    return {"survival": step(r["time"], r["survival"], at), "std_err": step(r["time"], r["std_err"], at)}


@of("polars-statistics", "logrank_test", "statistic", "p_value")
def _(time, event, group):
    import polars as pl
    import polars_statistics as ps
    d = pl.DataFrame({"t": f(time), "e": np.asarray(event).astype(int), "g": [str(g) for g in group]})
    r = d.select(ps.log_rank("t", "e", "g").alias("k"))["k"][0]
    return {"statistic": r["statistic"], "p_value": r["p_value"]}


@of("polars-statistics", "cox_regression", "coef", "std_err")
def _(time, event, X):
    import polars as pl
    import polars_statistics as ps
    X = f(X)
    names = [f"x{i}" for i in range(X.shape[1])]
    d = pl.DataFrame({"t": f(time), "e": np.asarray(event).astype(int), **{n: X[:, i] for i, n in enumerate(names)}})
    r = d.select(ps.coxph("t", "e", *names).alias("k"))["k"][0]
    return {"coef": f(r["coefficients"]), "std_err": f(r["std_errors"])}


@of("pystatistics", "kaplan_meier", "survival", "std_err")
def _(time, event):
    from pystatistics.survival import kaplan_meier
    r = kaplan_meier(f(time), np.asarray(event).astype(int))
    show("pystatistics km", [k for k in dir(r) if k[0] != "_"])
    at = deaths(time, event)
    se = next(getattr(r, k) for k in ("se", "std_err", "std_error") if hasattr(r, k))
    return {"survival": step(r.time, r.survival, at), "std_err": step(r.time, se, at)}


@of("pystatistics", "logrank_test", "statistic", "p_value")
def _(time, event, group):
    from pystatistics.survival import survdiff
    r = survdiff(f(time), np.asarray(event).astype(int), np.unique(np.asarray(group), return_inverse=True)[1])
    return {"statistic": r.statistic, "p_value": r.p_value}


@of("pystatistics", "cox_regression", "coef", "std_err")
def _(time, event, X):
    from pystatistics.survival import coxph
    r = coxph(f(time), np.asarray(event).astype(int), f(X))
    show("pystatistics cox", [k for k in dir(r) if k[0] != "_"])
    return {"coef": f(next(getattr(r, k) for k in ("coefficients", "coef") if hasattr(r, k))),
            "std_err": f(next(getattr(r, k) for k in ("standard_errors", "se", "std_err") if hasattr(r, k)))}


@of("survival", "kaplan_meier", "survival", "std_err")
def _(time, event):
    import survival
    from survival import _survival as s
    r = s.survfitkm(f(time), np.asarray(event).astype(int))
    r = r[0] if isinstance(r, list) else r
    show("survival km", [k for k in dir(r) if k[0] != "_"])
    at = deaths(time, event)
    surv = next(getattr(r, k) for k in ("surv", "survival", "estimate") if hasattr(r, k))
    return {"survival": step(r.time, surv, at), "std_err": step(r.time, f(r.std_err) * f(surv), at)}


@of("survival", "logrank_test", "statistic", "p_value")
def _(time, event, group):
    from survival import _survival as s
    r = s.survdiff(f(time), np.asarray(event).astype(int), np.unique(np.asarray(group), return_inverse=True)[1])
    return {"statistic": r.chisq, "p_value": r.pvalue}


@of("survival", "cox_regression", "coef", "std_err")
def _(time, event, X):
    from survival import _survival as s
    r = s.coxph_fit(f(time), np.asarray(event).astype(int), f(X))
    show("survival cox", [k for k in dir(r) if k[0] != "_"])
    v = f(next(getattr(r, k) for k in ("var", "variance", "vcov") if hasattr(r, k)))
    return {"coef": f(next(getattr(r, k) for k in ("coefficients", "coef") if hasattr(r, k))), "std_err": np.sqrt(np.diag(v))}


@of("SurvivalEVAL", "kaplan_meier", "survival", "std_err")
def _(time, event):
    from SurvivalEVAL.nonparametric_estimator.single_event.kaplan_meier import KaplanMeier
    m = KaplanMeier(f(time), np.asarray(event).astype(int))
    at = deaths(time, event)
    return {"survival": step(m.survival_times, m.survival_probabilities, at), "std_err": np.sqrt(f(m.predict_variance(at)))}


@of("survivalgpu", "cox_regression", "coef", "std_err")
def _(time, event, X):
    from survivalgpu.coxph import coxph_numpy
    t = np.unique(f(time), return_inverse=True)[1] + 1
    r = coxph_numpy(x=f(X), start=np.zeros_like(t), stop=t, deaths=np.asarray(event).astype(int), device="cpu")
    return {"coef": np.ravel(r["coef"]), "std_err": np.ravel(r["std"])}


@of("survivalpredict", "kaplan_meier", "survival")
def _(time, event):
    from survivalpredict._nonparametric import get_kaplan_meier_survival_curve as g
    t = np.unique(f(time), return_inverse=True)[1] + 1
    s = g(np.asarray(event).astype(bool), t.astype(np.int64), int(t.max()), False)
    return {"survival": f(s)[np.unique(t[np.asarray(event) == 1]) - 1]}


@of("survivalpredict", "cox_regression", "coef")
def _(time, event, X):
    from survivalpredict.estimators import CoxProportionalHazard
    t = (np.unique(f(time), return_inverse=True)[1] + 1).astype(np.int64)
    m = CoxProportionalHazard(ties="efron", tol=1e-12, max_iter=200)
    m.fit(f(X), t, np.asarray(event).astype(bool))
    show("survivalpredict cox", [k for k in vars(m)])
    return {"coef": np.ravel(m.coef_)}


@of("survivors", "kaplan_meier", "survival")
def _(time, event):
    from survivors.external.nonparametric import KaplanMeier
    m = KaplanMeier()
    m.fit(f(time), np.asarray(event).astype(int))
    return {"survival": step(m.timeline, f(m.survival_function)[1:], deaths(time, event))}


@of("survivors", "logrank_test", "statistic")
def _(time, event, group):
    from survivors.criteria import logrank
    g = np.unique(np.asarray(group), return_inverse=True)[1]
    t, e = f(time), np.asarray(event).astype(int)
    r = logrank(t[g == 0], t[g == 1], e[g == 0], e[g == 1])
    show("survivors logrank", r)
    return {"statistic": float(r)}


@of("actuarial-science-ai999x", "kaplan_meier", "survival")
def _(time, event):
    import actuarial_science_ai999x as a
    return {"survival": [answer(a.solve("act_kaplan_meier", {"times": f(time).tolist(), "events": f(event).tolist(), "t": float(t)}))["S"] for t in deaths(time, event)]}


# ----- pooled studies
@of("PyMARE", "random_effects", "mean", "std_err", "tau2")
def _(estimate, variance):
    from pymare.estimators import DerSimonianLaird
    y, v = f(estimate)[:, None], f(variance)[:, None]
    m = DerSimonianLaird().fit(y=y, v=v, X=np.ones_like(y))
    p = m.params_
    return {"mean": np.ravel(p["fe_params"])[0], "std_err": math.sqrt(np.ravel(p["inv_cov"])[0]), "tau2": np.ravel(p["tau2"])[0]}


@of("PyMetaAnalysis", "random_effects", "mean", "std_err", "tau2")
def _(estimate, variance):
    from meta_analyze import meta_analysis
    r = meta_analysis(effect=f(estimate), variance=f(variance), tau2_method="DL")
    show("PyMetaAnalysis", [k for k in dir(r) if k[0] != "_"])
    pick = lambda *k: next(getattr(r, x) for x in k if hasattr(r, x))
    return {"mean": pick("estimate", "effect", "pooled_effect"), "std_err": pick("standard_error", "se"), "tau2": pick("tau2")}


@of("PyMetaAnalysis", "mantel_haenszel", "odds_ratio", "log_std_err", "ci_low", "ci_high")
def _(tables):
    from meta_analyze.estimators.mantel_haenszel import fit_mantel_haenszel
    t = f(tables)
    r = fit_mantel_haenszel(t[:, 0, 0], t[:, 0, 1], t[:, 1, 0], t[:, 1, 1], measure="OR", confidence_level=0.95)
    show("PyMetaAnalysis MH", r)
    pick = lambda *k: next(getattr(r, x) for x in k if hasattr(r, x))
    e, s = pick("estimate", "effect"), pick("standard_error", "se")
    return {"odds_ratio": math.exp(e), "log_std_err": s, "ci_low": math.exp(e - 1.959963984540054 * s), "ci_high": math.exp(e + 1.959963984540054 * s)}


@of("pystatsbio", "random_effects", "mean", "std_err", "tau2")
def _(estimate, variance):
    from pystatsbio.meta import rma
    r = rma(f(estimate), f(variance), method="DL")
    return {"mean": r.estimate, "std_err": r.se, "tau2": r.tau2}


@of("pystatsbio", "mantel_haenszel", "odds_ratio", "ci_low", "ci_high")
def _(tables):
    from pystatsbio.epi import mantel_haenszel
    r = mantel_haenszel(f(tables))
    show("pystatsbio MH", [k for k in dir(r) if k[0] != "_"])
    pick = lambda *k: next(getattr(r, x) for x in k if hasattr(r, x))
    e = r.pooled_estimate
    return {"odds_ratio": e.estimate, "ci_low": e.ci_lower, "ci_high": e.ci_upper}


@of("meta-analysis-calculator-cli", "random_effects", "mean", "std_err", "tau2")
def _(estimate, variance):
    from meta_calc.effects import StudyEffect
    from meta_calc.pooling import pool
    r = pool([StudyEffect(str(i), float(e), math.sqrt(v), "MD") for i, (e, v) in enumerate(zip(f(estimate), f(variance)))], model="dl")
    return {"mean": r.effect, "std_err": r.se, "tau2": r.tau2}


@of("meta-analysis-calculator-cli", "mantel_haenszel", "odds_ratio", "log_std_err", "ci_low", "ci_high")
def _(tables):
    from meta_calc.effects import StudyEffect
    from meta_calc.pooling import pool
    s = []
    for i, ((a, b), (c, d)) in enumerate(f(tables)):
        s.append(StudyEffect(str(i), math.log(max(a * d, .1) / max(b * c, .1)), math.sqrt(sum(1 / max(x, .5) for x in (a, b, c, d))), "OR", e1=int(a), n1=int(a + b), e2=int(c), n2=int(c + d)))
    r = pool(s, model="mh")
    return {"odds_ratio": math.exp(r.effect), "log_std_err": r.se, "ci_low": math.exp(r.ci_low), "ci_high": math.exp(r.ci_high)}


@of("PythonMeta", "mantel_haenszel", "odds_ratio", "ci_low", "ci_high")
def _(tables):
    import PythonMeta as PMA
    m = PMA.Meta()
    m.datatype, m.models, m.algorithm, m.effect = "CATE", "Fixed", "MH", "OR"
    r = m.meta([[a, a + b, c, c + d, f"s{i}"] for i, ((a, b), (c, d)) in enumerate(f(tables).tolist())])
    show("PythonMeta", r[0])
    return {"odds_ratio": r[0][1], "ci_low": r[0][3], "ci_high": r[0][4]}


# ----- regression
def clustered(options):
    def one(y, X, cluster):
        import polars as pl
        from econometricsmodels import OLS, OLSOptions
        X = f(X)
        names = ["const" if np.ptp(X[:, i]) == 0 else f"x{i}" for i in range(X.shape[1])]
        d = pl.DataFrame({"y": f(y), "g": np.unique(np.asarray(cluster), return_inverse=True)[1], **{n: X[:, i] for i, n in enumerate(names) if n != "const"}})
        r = OLS(d, y="y", x=[n for n in names if n != "const"], options=OLSOptions(cov_type="cluster", cluster="g", **options)).fit()
        show("econometricsmodels", r.params)
        return {"coef": [r.params[n] for n in names], "std_err": [r.std_errors[n] for n in names]}
    return one


of("econometricsmodels", "ols_cluster", "coef", "std_err")(clustered({}))

# ----- packages with more users
@of("trikit", "mack_chain_ladder", "reserve", "std_err", "total_std_err")
def _(triangle):
    import pandas as pd
    from trikit import totri
    x = f(triangle)
    n = len(x)
    d = pd.DataFrame([{"origin": 2001 + i, "dev": j + 1, "value": x[i, j]} for i in range(n) for j in range(n) if np.isfinite(x[i, j])])
    s = totri(d, tri_type="cum", data_format="cum", data_shape="tabular").mack_cl().summary
    show("trikit", s.iloc[:, :8].to_string())
    return {"reserve": f(s["reserve"])[:-1], "std_err": f(s["std_error"])[:-1], "total_std_err": s["std_error"].iloc[-1]}


def fixed(category):
    def one(y, X, first, second=None):
        import pandas as pd
        from fixedeffect.fe import fixedeffect
        X = f(X)
        keep = [j for j in range(X.shape[1]) if not np.all(X[:, j] == X[0, j])]
        d = pd.DataFrame({f"x{j}": X[:, j] for j in keep})
        d["y"], d["a"] = f(y), np.unique(np.asarray(first), return_inverse=True)[1]
        g = ["a"]
        if second is not None:
            d["b"] = np.unique(np.asarray(second), return_inverse=True)[1]
            g.append("b")
        r = fixedeffect(data_df=d, dependent=["y"], exog_x=[f"x{j}" for j in keep], category=[], cluster=g, no_print=True).fit()
        show("fixedeffect", (r.params.to_dict() if hasattr(r.params, "to_dict") else r.params, r.bse))
        b, s = pd.Series(r.params), pd.Series(r.bse)
        at = [f"x{j}" if j in keep else next(k for k in b.index if str(k).startswith("x") is False) for j in range(X.shape[1])]
        return {"coef": f(b[at]), "std_err": f(s[at])}
    return one


of("FixedEffectModel", "ols_cluster", "coef", "std_err")(fixed(()))
of("FixedEffectModel", "ols_two_way_cluster", "coef", "std_err")(fixed(()))


@of("econtools", "ols_cluster", "coef", "std_err")
def _(y, X, cluster):
    import pandas as pd
    from econtools.metrics import reg
    X = f(X)
    names = [f"x{j}" for j in range(X.shape[1])]
    d = pd.DataFrame(X, columns=names)
    d["y"], d["g"] = f(y), np.unique(np.asarray(cluster), return_inverse=True)[1]
    r = reg(d, "y", names, vce_type="cluster", cluster="g")
    return {"coef": f(r.beta[names]), "std_err": f(r.se[names])}


@of("torchsurv", "kaplan_meier", "survival")
def _(time, event):
    import torch
    from torchsurv.stats.kaplan_meier import KaplanMeierEstimator
    m = KaplanMeierEstimator()
    m(torch.tensor(np.asarray(event) == 1), torch.tensor(f(time)))
    return {"survival": step(m.time.numpy(), m.km_est.numpy(), deaths(time, event))}


def torch_cox(time, event, X):
    import torch
    from scipy.optimize import minimize
    from torchsurv.loss.cox import neg_partial_log_likelihood as loss
    e, t, X = torch.tensor(np.asarray(event) == 1), torch.tensor(f(time)), torch.tensor(f(X))
    total = lambda b: loss(X @ b, e, t, ties_method="efron", reduction="sum", checks=False)

    def both(b):
        b = torch.tensor(b, requires_grad=True)
        v = total(b)
        v.backward()
        return float(v), b.grad.numpy()

    b = minimize(both, np.zeros(X.shape[1]), jac=True, method="BFGS", options={"gtol": 1e-9}).x
    h = torch.autograd.functional.hessian(total, torch.tensor(b)).numpy()
    return {"coef": b, "std_err": np.sqrt(np.diag(np.linalg.inv(h)))}


of("torchsurv", "cox_regression", "coef", "std_err")(torch_cox)


@of("pycox", "kaplan_meier", "survival")
def _(time, event):
    from pycox.utils import kaplan_meier
    s = kaplan_meier(f(time), np.asarray(event).astype(int))
    return {"survival": step(s.index.values, s.values, deaths(time, event))}


@of("kaplanmeier", "logrank_test", "statistic", "p_value")
def _(time, event, group):
    import kaplanmeier as km
    r = km.fit(f(time), np.asarray(event).astype(int), np.asarray(group))
    show("kaplanmeier", {k: v for k, v in r.items() if np.ndim(v) == 0})
    return {"statistic": r["logrank_Z"], "p_value": r["logrank_P"]}


@of("gseapy", "benjamini_hochberg", "adjusted")
def _(p):
    from gseapy.stats import multiple_testing_correction
    return {"adjusted": multiple_testing_correction(f(p), method="benjamini-hochberg")[0]}


@of("mne", "benjamini_hochberg", "adjusted")
def _(p):
    from mne.stats import fdr_correction
    return {"adjusted": fdr_correction(f(p))[1]}


@of("goatools", "benjamini_hochberg", "adjusted")
def _(p):
    from goatools.multiple_testing import Methods
    show("goatools", [k for k in dir(Methods) if k[0] != "_"])
    from goatools.multiple_testing import FDR  # noqa: F401
    raise NotImplementedError("simulation")


def survey(kind):
    def one(y, label, size):
        import polars as pl
        import svy
        y, label = f(y), np.asarray(label).astype(str)
        d = pl.DataFrame({"y": y, "g": label})
        if kind == "stratified":
            size = {str(k): v for k, v in size.items()}
            n = {k: int((label == k).sum()) for k in set(label)}
            d = d.with_columns(pl.Series("w", [size[k] / n[k] for k in label]), pl.Series("N", [float(size[k]) for k in label]))
            design = svy.Design(stratum="g", wgt="w", pop_size="N")
        else:
            d = d.with_columns(pl.lit(1.0 * size / len(set(label))).alias("w"), pl.lit(float(size)).alias("N"))
            design = svy.Design(psu="g", wgt="w", pop_size="N")
        r = svy.Sample(d, design).estimation.mean("y")
        show("svy", r)
        e = r.estimates[0] if hasattr(r, "estimates") else r
        show("svy one", [k for k in dir(e) if k[0] != "_"])
        return {"mean": getattr(e, "est", None), "std_err": getattr(e, "se", None)}
    return one


of("svy", "stratified_mean", "mean", "std_err")(survey("stratified"))
of("svy", "cluster_mean", "mean", "std_err")(survey("cluster"))


# ----- packages of npm, through bridge.mjs
class Node:
    here = None

    def __init__(self, package):
        import subprocess
        self.p = subprocess.Popen(["node", f"{Node.here}/bridge.mjs", package], stdin=-1, stdout=-1, text=True, encoding="utf-8", cwd=Node.here)

    def __call__(self, method, *arguments):
        self.p.stdin.write(json.dumps({"method": method, "args": arguments}, default=lambda a: np.asarray(a).tolist()) + "\n")
        self.p.stdin.flush()
        out = json.loads(self.p.stdout.readline() or '{"failed": "the bridge closed"}')
        if out.get("failed"):
            raise RuntimeError(out["failed"])
        return out


NODE = {}


def npm(package, method, *only):
    def one(*arguments):
        if package not in NODE:
            NODE[package] = Node(package)
        arguments = [np.asarray(a).tolist() if not isinstance(a, dict) else a for a in arguments]
        if method == "logrank_test":
            arguments[2] = np.unique(np.asarray(arguments[2]), return_inverse=True)[1].tolist()
        r = NODE[package](method, *arguments)
        if "raw" in r:
            show(f"{package} {method}", r.pop("raw"))
        r = {k: np.array(v, dtype=float) if isinstance(v, list) else v for k, v in r.items()}
        if method == "kaplan_meier":
            at = deaths(*arguments)
            r = {k: step(r["time"], r[k], at, 1.0 if k == "survival" else 0.0) for k in r if k != "time"}
        return r
    of("npm:" + package, method, *only)(one)


for package, method, *only in (
    ("@numero-uno-jpn/rstats", "kaplan_meier", "survival", "std_err"), ("@numero-uno-jpn/rstats", "logrank_test", "statistic", "p_value"),
    ("@numero-uno-jpn/rstats", "cox_regression", "coef", "std_err"), ("@numero-uno-jpn/rstats", "icc_agreement", "single", "average"),
    ("@numero-uno-jpn/rstats", "random_effects", "mean", "std_err", "tau2"), ("@numero-uno-jpn/rstats", "benjamini_hochberg", "adjusted"),
    ("@numero-uno-jpn/rstats", "mantel_haenszel", "odds_ratio", "log_std_err"),
    ("@statlab/core", "logrank_test", "statistic", "p_value"), ("@statlab/core", "cox_regression", "coef", "std_err"),
    ("@statlab/core", "icc_agreement", "single"), ("@statlab/core", "random_effects", "mean", "std_err", "tau2"),
    ("statcore", "kaplan_meier", "survival", "std_err"), ("statcore", "logrank_test", "statistic", "p_value"), ("statcore", "benjamini_hochberg", "adjusted"),
    ("klar-charts", "kaplan_meier", "survival"), ("klar-charts", "logrank_test", "statistic", "p_value"), ("klar-charts", "benjamini_hochberg", "adjusted"),
    ("klar-charts", "random_effects", "mean"),
    ("@mark1russell7/rigor-statistics", "kaplan_meier", "survival", "std_err"),
    ("@fullstax/kaplan-meier-estimator", "kaplan_meier", "survival"),
    ("kaplan-meier", "kaplan_meier", "survival"), ("kaplan-meier", "logrank_test", "statistic", "p_value"),
    ("@tpmjs/tools-multiple-testing-adjust", "benjamini_hochberg", "adjusted"),
    ("dsh-meta-analysis", "random_effects", "mean", "std_err", "tau2"),
    ("@danielsimonjr/mathts-statistics", "logrank_test", "statistic", "p_value"), ("@danielsimonjr/mathts-statistics", "cox_regression", "coef", "std_err"),
    ("@stdlib/stats-padjust", "benjamini_hochberg", "adjusted"),
):
    npm(package, method, *only)

SHOWN = set()


def answer(r):
    show("answer", (type(r).__name__, [k for k in dir(r) if k[0] != "_"], r))
    for k in ("value", "result", "values", "outputs", "answer"):
        v = getattr(r, k, None)
        if isinstance(v, dict):
            return v
    return dict(r)


def show(name, what):
    if name not in SHOWN:
        SHOWN.add(name)
        print(f"   [{name}] {str(what)[:700]}", file=sys.stderr)


def main(package):
    import importlib.metadata as md
    if package.startswith("npm:"):
        Node.here = sys.argv[2]
        version = json.load(open(f"{Node.here}/node_modules/{package[4:]}/package.json", encoding="utf-8"))["version"]
    else:
        version = md.version(package)
    for method, function, only in TODO[package]:
        entry, ours, out = ENTRIES[method], load(method), {"package": package, "version": version, "method": method, "only": only}
        try:
            call(function, entry.examples[0].arguments())
            both = completed(function, ours, only)
            out["examples"] = against_examples(both, entry)
            out["laws"] = against_laws(both, entry)
            if out["examples"] or out["laws"]:
                c = convention_of(function, method, entry, only)
                out["convention"] = c.name if c else None
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"[:400]
            out["where"] = traceback.format_exc().strip().splitlines()[-3:][:2]
        print(json.dumps(out, ensure_ascii=False, default=str), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--list":
        print(" ".join(TODO))
    else:
        main(sys.argv[1])
