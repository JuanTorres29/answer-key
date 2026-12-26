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
    r = a.act_buhlmann_straub(X=f(ratio).tolist(), m=f(weight).tolist())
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
    r = a.act_mack_standard_error(T=np.nan_to_num(f(triangle)).tolist())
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
    r = coxph_numpy(x=f(X), stop=t, deaths=np.asarray(event).astype(int), device="cpu")
    return {"coef": np.ravel(r["coef"]), "std_err": np.ravel(r["std"])}


@of("survivalpredict", "kaplan_meier", "survival")
def _(time, event):
    from survivalpredict._nonparametric import get_kaplan_meier_survival_curve as g
    t = np.unique(f(time), return_inverse=True)[1] + 1
    s = g(np.asarray(event).astype(bool), t.astype(np.int64), int(t.max()))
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
    return {"survival": [a.act_kaplan_meier(times=f(time).tolist(), events=f(event).tolist(), t=float(t))["S"] for t in deaths(time, event)]}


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
    low, high = (r.conf_int if hasattr(r, "conf_int") else (pick("ci_lower"), pick("ci_upper")))
    return {"odds_ratio": pick("estimate", "pooled_estimate"), "ci_low": low, "ci_high": high}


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
        names = [f"x{i}" for i in range(X.shape[1])]
        d = pl.DataFrame({"y": f(y), "g": np.unique(np.asarray(cluster), return_inverse=True)[1], **{n: X[:, i] for i, n in enumerate(names)}})
        r = OLS(d, y="y", x=names, options=OLSOptions(cov_type="cluster", cluster="g", **options)).fit()
        show("econometricsmodels", r.params)
        return {"coef": [r.params[n] for n in names], "std_err": [r.std_errors[n] for n in names]}
    return one


of("econometricsmodels", "ols_cluster", "coef", "std_err")(clustered({"add_intercept": False}))
SHOWN = set()


def show(name, what):
    if name not in SHOWN:
        SHOWN.add(name)
        print(f"   [{name}] {str(what)[:700]}", file=sys.stderr)


def main(package):
    import importlib.metadata as md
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
