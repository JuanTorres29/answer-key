"""The bank: what is already known about each method.

Two kinds of answer. A published example is a data set with the numbers someone else
printed, kept as text so that the digits they gave are the digits compared. A law is
something the method must obey on any data; it needs no data set and no other program.
Nothing here was produced by running the functions in `methods/`.
"""

import dataclasses
import typing

import numpy as np
from scipy import stats

from . import data


@dataclasses.dataclass
class Example:
    """Published numbers for one data set."""

    name: str
    data: str                     # what the data are, in words
    arguments: typing.Callable    # () -> arguments for the function
    published: dict               # output -> the number, or numbers, as printed
    source: str
    pick: typing.Callable = None  # from the function's results to what the source prints
    table: str = None             # file with the data, when they do not fit in a line


@dataclasses.dataclass
class Law:
    """Something that holds exactly, whatever the data."""

    text: str
    check: typing.Callable        # (function, random generator) -> pairs that must agree


@dataclasses.dataclass
class Entry:
    title: str
    examples: list
    laws: list
    sample: typing.Callable       # random generator -> plausible arguments


def _pairs(first, second, *names):
    return [(first[name], second[name]) for name in names or first]


def _lines(rows):
    return " | ".join(" ".join(map(str, row)) for row in rows)


# --------------------------------------------------------------------------- survival


def _survival_data(rng, censored=True):
    n = int(rng.integers(20, 80))
    time = np.ceil(rng.exponential(12, n) + 0.01)
    event = rng.random(n) < 0.7 if censored else np.ones(n, bool)
    if event.sum() < 5:
        event[:5] = True
    return time, event.astype(int)


def _two_groups(rng):
    time, event = _survival_data(rng)
    group = np.array(["control", "treated"])[(rng.random(len(time)) < 0.5).astype(int)]
    group[:2] = ["control", "treated"]
    # a treatment that works a little
    time = np.where(group == "treated", np.ceil(time * 1.3), time)
    return time, event, group


SIX_MP_TEXT = ", ".join(f"{t}{'' if e else '+'}" for t, e in data.SIX_MP)


def _six_mp():
    time, event = zip(*data.SIX_MP)
    return list(time), list(event)


def _km_no_censoring(f, rng):
    time, event = _survival_data(rng, censored=False)
    got, n = f(time, event), len(time)
    alive = np.array([np.mean(time > t) for t in got["time"]])
    keep = alive > 0
    return [
        (got["survival"], alive),
        (got["std_err"][keep], np.sqrt(alive * (1 - alive) / n)[keep]),
    ]


def _km_twice(f, rng):
    time, event = _survival_data(rng)
    one, two = f(time, event), f(np.tile(time, 2), np.tile(event, 2))
    return [
        (one["survival"], two["survival"]),
        (one["std_err"], two["std_err"] * np.sqrt(2)),
    ]


def _km_units(f, rng):
    time, event = _survival_data(rng)
    return _pairs(f(time, event), f(time * 7, event), "survival", "std_err")


KAPLAN_MEIER = Entry(
    title="Kaplan-Meier survival curve with Greenwood standard errors",
    examples=[
        Example(
            name="Remission of leukemia on 6-MP (Freireich et al., 1963)",
            data="Weeks in remission of 21 patients; `+` marks those still in remission: "
            + SIX_MP_TEXT + ".",
            arguments=_six_mp,
            published={
                "time": ["6", "7", "10", "13", "16", "22", "23"],
                "survival": [
                    "0.8571", "0.8067", "0.7529", "0.6902", "0.6275", "0.5378", "0.4482",
                ],
                "std_err": [
                    "0.0764", "0.0869", "0.0963", "0.1068", "0.1141", "0.1282", "0.1346",
                ],
            },
            source="G. Rodriguez, Kaplan-Meier (output of Stata), "
            "https://grodri.github.io/demography/kaplanmeier. N. Reid prints the same numbers "
            "from R, https://www.utstat.toronto.edu/reid/sta410/survivalR.pdf",
        )
    ],
    laws=[
        Law(
            "Without censoring, `survival` at t is S, the share of subjects whose time is "
            "longer than t, and `std_err` is exactly sqrt(S (1 - S) / n).",
            _km_no_censoring,
        ),
        Law(
            "Entering every subject twice leaves `survival` as it was and divides `std_err` "
            "by sqrt(2).",
            _km_twice,
        ),
        Law(
            "Changing the unit of time changes neither `survival` nor `std_err`.",
            _km_units,
        ),
    ],
    sample=_survival_data,
)


def _both_groups():
    time, event = _six_mp()
    n = len(data.PLACEBO)
    return time + data.PLACEBO, event + [1] * n, ["6-MP"] * len(time) + ["placebo"] * n


def _logrank_swap(f, rng):
    time, event, group = _two_groups(rng)
    other = np.where(group == "control", "z", "a")
    one, two = f(time, event, group), f(time, event, other)
    return _pairs(one, two, "statistic", "p_value") + [
        (one["observed"] + two["observed"], np.sum(event)),
        (one["expected"] + two["expected"], np.sum(event)),
    ]


def _logrank_one_time(f, rng):
    n = int(rng.integers(20, 60))
    group = np.repeat(["a", "b"], [n // 3, n - n // 3])
    event = (rng.random(n) < 0.5).astype(int)
    event[:2], event[-2:] = [0, 1], [0, 1]
    time = np.where(event == 1, 5.0, 9.0)
    table = [[np.sum((group == g) & (event == e)) for e in (0, 1)] for g in "ab"]
    pearson = stats.chi2_contingency(table, correction=False)[0]
    return [(f(time, event, group)["statistic"], (n - 1) / n * pearson)]


def _logrank_order(f, rng):
    time, event, group = _two_groups(rng)
    return _pairs(f(time, event, group), f(time**2 + 3, event, group))


def _logrank_same(f, rng):
    time, event = _survival_data(rng)
    group = np.repeat(["a", "b"], len(time))
    got = f(np.tile(time, 2), np.tile(event, 2), group)
    return [
        (got["statistic"] + 1, 1.0),
        (got["p_value"], 1.0),
        (got["expected"], np.sum(event)),
    ]


LOGRANK = Entry(
    title="Log-rank test of two groups",
    examples=[
        Example(
            name="6-MP against placebo (Freireich et al., 1963)",
            data="Weeks in remission; `+` marks those still in remission. 6-MP: "
            + SIX_MP_TEXT + ". Placebo, all relapsed: "
            + ", ".join(map(str, data.PLACEBO))
            + ". The label `6-MP` sorts first.",
            arguments=_both_groups,
            published={
                "observed": "9", "expected": "19.3", "statistic": "16.7929",
                "p_value": "0.0000417",
            },
            source="Statistic: T. O'Brien, First survival analysis handout (output of SAS), "
            "https://webpages.math.luc.edu/~tobrien/courses/newab/SurviveHO1.pdf. The rest: "
            "N. Reid, STA 410 (output of R), "
            "https://www.utstat.toronto.edu/reid/sta410/survivalR.pdf",
        )
    ],
    laws=[
        Law(
            "Swapping the two labels leaves `statistic` and `p_value` unchanged. The "
            "`observed` of both groups add up to all the events, and so do the `expected`.",
            _logrank_swap,
        ),
        Law(
            "If all events happen at one same time and nobody has left before, `statistic` "
            "is (n - 1) / n times Pearson's chi-square, without continuity correction, of the "
            "2 x 2 table of group by event.",
            _logrank_one_time,
        ),
        Law(
            "Only the order of the times matters: an increasing transformation of time leaves "
            "every output unchanged.",
            _logrank_order,
        ),
        Law("Two identical groups give `statistic` 0 and `p_value` 1.", _logrank_same),
    ],
    sample=_two_groups,
)


def _covariates(rng, ties=True):
    n, k = int(rng.integers(40, 90)), int(rng.integers(1, 4))
    X = np.column_stack([rng.normal(0, 1, (n, k - 1)), rng.random(n) < 0.5]).astype(float)
    time = rng.exponential(10 * np.exp(-X @ rng.uniform(-0.8, 0.8, k))) + 0.01
    event = (rng.random(n) < 0.75).astype(int)
    return np.ceil(time) if ties else time, event, X


def _gehan():
    time, event, _ = _both_groups()
    return time, event, np.r_[np.ones(21), np.zeros(21)][:, None]


def _cox_order(f, rng):
    time, event, X = _covariates(rng)
    return _pairs(f(time, event, X), f(time**3 + 5, event, X))


def _cox_units(f, rng):
    time, event, X = _covariates(rng)
    one, two = f(time, event, X), f(time, event, 4 * X + 9)
    return [
        (one["coef"], 4 * two["coef"]),
        (one["std_err"], 4 * two["std_err"]),
        (one["lr_statistic"], two["lr_statistic"]),
    ]


def _cox_derivatives(f, rng):
    time, event, X = _covariates(rng, ties=False)
    x = X[:, -1] + 0.3 * np.arange(len(X)) / len(X)
    got = f(time, event, x[:, None])
    slope, curvature = 0.0, 0.0
    for t, own in zip(time[event == 1], x[event == 1]):
        there = x[time >= t]
        weight = np.exp(got["coef"][0] * (there - x.mean()))
        mean = np.average(there, weights=weight)
        slope += own - mean
        curvature += np.average((there - mean) ** 2, weights=weight)
    error = got["std_err"][0]  # times it, the sum is how far the coefficient is, in errors
    return [(1 + slope * error, 1.0), (error, 1 / np.sqrt(curvature))]


COX = Entry(
    title="Cox regression with Efron's handling of ties",
    examples=[
        Example(
            name="Remission of leukemia (Freireich et al., 1963; analyzed in Cox, 1972)",
            data="Weeks in remission of 42 patients; `+` marks those still in remission. "
            "6-MP: " + SIX_MP_TEXT + ". Placebo: " + ", ".join(map(str, data.PLACEBO)) + ". "
            "One covariate: 1 for 6-MP and 0 for placebo.",
            arguments=_gehan,
            published={"coef": "-1.572125", "std_err": "0.4124", "lr_statistic": "16.35"},
            source="G. Rodriguez, Cox proportional hazards with two groups (stcox with the "
            "option efron, and coxph of R), https://grodri.github.io/survival/cox",
        )
    ],
    laws=[
        Law(
            "Only the order of the times matters: any increasing change of the unit of time "
            "leaves everything as it was.",
            _cox_order,
        ),
        Law(
            "Replacing a covariate x by c x + d, with c > 0, divides `coef` and `std_err` by c "
            "and leaves `lr_statistic` as it was.",
            _cox_units,
        ),
        Law(
            "With one covariate and no tied times, let m and v be the mean and the variance of "
            "the covariate among those at risk at an event, weighted by exp(coef x). The sum "
            "over the events of x - m, with x that of the subject who had the event, is 0, and "
            "`std_err` is one over the square root of the sum of the v.",
            _cox_derivatives,
        ),
    ],
    sample=_covariates,
)


# --------------------------------------------------------------------------- agreement


def _ratings(rng):
    n, k = int(rng.integers(8, 30)), int(rng.integers(3, 6))
    subject, rater = rng.normal(0, 2, (n, 1)), rng.normal(0, 1, (1, k))
    return (np.round(20 + subject + rater + rng.normal(0, 1, (n, k)), 1),)


def _icc_units(f, rng):
    (x,) = _ratings(rng)
    return _pairs(f(x), f(3 * x - 40))


def _icc_spearman_brown(f, rng):
    (x,) = _ratings(rng)
    got, k = f(x), x.shape[1]
    return [(got["average"], k * got["single"] / (1 + (k - 1) * got["single"]))]


def _icc_two_raters(f, rng):
    first = rng.normal(50, 8, int(rng.integers(8, 30)))
    gap, s2 = rng.uniform(2, 10), first.var(ddof=1)
    got = f(np.column_stack([first, first + gap]))
    return [(got["single"], s2 / (s2 + gap**2 / 2))]


def _icc_perfect(f, rng):
    first = rng.normal(50, 8, 12)
    got = f(np.column_stack([first] * 4))
    return [(got["single"], 1.0), (got["average"], 1.0)]


ICC = Entry(
    title="Intraclass correlation for absolute agreement, two-way random effects",
    examples=[
        Example(
            name="Six subjects scored by four judges (Shrout and Fleiss, 1979)",
            data="One line per subject: " + _lines(data.JUDGES) + ".",
            arguments=lambda: (data.JUDGES,),
            published={"single": "0.29", "average": "0.62"},
            source="D. Howell, Intraclass correlation (output of the R package psych), "
            "https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html",
        )
    ],
    laws=[
        Law(
            "Multiplying every rating by a constant other than zero, or adding a constant to "
            "every rating, changes neither value.",
            _icc_units,
        ),
        Law(
            "Both values are tied by the Spearman-Brown formula: `average` is "
            "k `single` / (1 + (k - 1) `single`).",
            _icc_spearman_brown,
        ),
        Law(
            "If a second rater always gives exactly g points more than the first, `single` is "
            "s2 / (s2 + g**2 / 2), where s2 is the variance (n - 1) of the first rater's "
            "scores.",
            _icc_two_raters,
        ),
        Law("Raters who agree on every subject give 1 for both values.", _icc_perfect),
    ],
    sample=_ratings,
)


# --------------------------------------------------------------------------- pooling


def _studies(rng):
    k = int(rng.integers(5, 25))
    v = rng.uniform(0.01, 0.12, k)
    return rng.normal(0.3, np.sqrt(v + rng.uniform(0, 0.08))), v


def _dl_equal_effects(f, rng):
    _, v = _studies(rng)
    got = f(np.full(len(v), 0.25), v)
    return [
        (got["mean"], 0.25),
        (got["tau2"] + 1, 1.0),
        (got["q"] + 1, 1.0),
        (got["std_err"], 1 / np.sqrt(np.sum(1 / v))),
    ]


def _dl_equal_variances(f, rng):
    y = rng.normal(0.3, 0.5, int(rng.integers(5, 25)))
    s2 = y.var(ddof=1)
    got = f(y, np.full(len(y), 0.4 * s2))
    return [
        (got["mean"], y.mean()),
        (got["tau2"], 0.6 * s2),
        (got["std_err"], np.sqrt(s2 / len(y))),
        (got["i2"], 60.0),
    ]


def _dl_units(f, rng):
    y, v = _studies(rng)
    one, two = f(y, v), f(10 * y, 100 * v)
    return _pairs(one, two, "q", "i2") + [
        (10 * one["mean"], two["mean"]),
        (10 * one["std_err"], two["std_err"]),
        (100 * one["tau2"], two["tau2"]),
    ]


RANDOM_EFFECTS = Entry(
    title="Random-effects meta-analysis, DerSimonian and Laird",
    examples=[
        Example(
            name="Six studies of Borenstein et al. (2009), chapter 14",
            data="Effects " + ", ".join(f"{y:.8f}" for y in data.STUDY_EFFECT)
            + ". Variances " + ", ".join(f"{v:.8f}" for v in data.STUDY_VARIANCE) + ".",
            arguments=lambda: (data.STUDY_EFFECT, data.STUDY_VARIANCE),
            published={
                "mean": "0.3582", "std_err": "0.1052", "tau2": "0.0373", "q": "12.0033",
                "i2": "58.34",
            },
            source="W. Viechtbauer, Introduction to Meta-Analysis with metafor (output of R), "
            "https://wviechtb.github.io/meta_analysis_books/borenstein2009.html",
        )
    ],
    laws=[
        Law(
            "If every study reports the same effect, `mean` is that effect, `tau2` and `q` "
            "are 0 and `std_err` is 1 / sqrt(sum(1 / v)).",
            _dl_equal_effects,
        ),
        Law(
            "If every variance equals v and the k effects have a larger variance s2 (k - 1), "
            "`mean` is the plain average, `tau2` is s2 - v, `std_err` is sqrt(s2 / k) and "
            "`i2` is 100 (1 - v / s2).",
            _dl_equal_variances,
        ),
        Law(
            "Multiplying the effects by c and the variances by c**2 multiplies `mean` and "
            "`std_err` by c and `tau2` by c**2, and leaves `q` and `i2` unchanged.",
            _dl_units,
        ),
    ],
    sample=_studies,
)


def _tables(rng):
    return (rng.integers(4, 90, (int(rng.integers(3, 9)), 2, 2)),)


def _mh_one_table(f, rng):
    table = rng.integers(4, 90, (1, 2, 2))
    (a, b), (c, d) = table[0].tolist()
    got = f(table)
    return [
        (got["odds_ratio"], a * d / (b * c)),
        (got["log_std_err"], np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)),
    ]


def _mh_swap(f, rng):
    (x,) = _tables(rng)
    one, two = f(x), f(x[:, ::-1, :])
    return [
        (one["odds_ratio"], 1 / two["odds_ratio"]),
        (one["log_std_err"], two["log_std_err"]),
        (one["ci_low"], 1 / two["ci_high"]),
        (one["ci_high"], 1 / two["ci_low"]),
    ]


def _mh_copies(f, rng):
    (x,) = _tables(rng)
    one, two = f(x), f(np.concatenate([x] * 4))
    return [
        (one["odds_ratio"], two["odds_ratio"]),
        (one["log_std_err"], 2 * two["log_std_err"]),
    ]


def _mh_interval(f, rng):
    got = f(*_tables(rng))
    return [
        (np.sqrt(got["ci_low"] * got["ci_high"]), got["odds_ratio"]),
        (np.log(got["ci_high"] / got["ci_low"]), 2 * 1.959964 * got["log_std_err"]),
    ]


MANTEL_HAENSZEL = Entry(
    title="Mantel-Haenszel common odds ratio, Robins-Breslow-Greenland interval",
    examples=[
        Example(
            name="Admissions to Berkeley in 1973 (Bickel et al., 1975)",
            data="One table per department, [[men admitted, women admitted], [men rejected, "
            f"women rejected]]: {data.BERKELEY}.",
            arguments=lambda: (data.BERKELEY,),
            published={
                "odds_ratio": "0.9046968", "ci_low": "0.7719074", "ci_high": "1.0603298",
            },
            source="Output of R's mantelhaen.test(UCBAdmissions), printed in "
            "https://www.datanovia.com/learn/biostatistics/categorical/"
            "cochran-mantel-haenszel-test-in-r",
        )
    ],
    laws=[
        Law(
            "With a single table, `odds_ratio` is a d / (b c) and `log_std_err` is "
            "sqrt(1/a + 1/b + 1/c + 1/d).",
            _mh_one_table,
        ),
        Law(
            "Swapping the two rows of every table turns `odds_ratio` into its reciprocal, "
            "leaves `log_std_err` unchanged and turns the ends of the interval into their "
            "reciprocals, in reverse order.",
            _mh_swap,
        ),
        Law(
            "Repeating every table four times leaves `odds_ratio` unchanged and halves "
            "`log_std_err`.",
            _mh_copies,
        ),
        Law(
            "The interval is symmetric on the log scale, 1.959964 standard errors to each "
            "side.",
            _mh_interval,
        ),
    ],
    sample=_tables,
)


# --------------------------------------------------------------------------- surveys


def _strata(rng):
    k = int(rng.integers(3, 6))
    sizes = {f"s{i}": int(rng.integers(60, 900)) for i in range(k)}
    y, stratum = [], []
    for i, (label, size) in enumerate(sizes.items()):
        n = int(rng.integers(6, max(8, size // 5)))
        y.append(rng.normal(50 + 12 * i, 6 + 2 * i, n))
        stratum += [label] * n
    return np.concatenate(y), np.array(stratum), sizes


def _strata_census(f, rng):
    y, stratum, _ = _strata(rng)
    sizes = {label: int(np.sum(stratum == label)) for label in np.unique(stratum)}
    got = f(y, stratum, sizes)
    return [(got["mean"], y.mean()), (got["std_err"] + 1, 1.0)]


def _strata_single(f, rng):
    n, size = int(rng.integers(20, 60)), int(rng.integers(100, 400))
    y = rng.normal(50, 9, n)
    got = f(y, np.full(n, "all"), {"all": size})
    return [
        (got["mean"], y.mean()),
        (got["std_err"], np.sqrt((1 - n / size) * y.var(ddof=1) / n)),
    ]


def _strata_proportional(f, rng):
    sample = {"a": 10, "b": 25, "c": 40}
    y = rng.normal(50, 9, 75)
    stratum = np.repeat(list(sample), list(sample.values()))
    got = f(y, stratum, {label: 12 * n for label, n in sample.items()})
    return [(got["mean"], y.mean())]


STRATIFIED = Entry(
    title="Mean of a stratified random sample",
    examples=[
        Example(
            name="Academic performance of California schools in 2000 (apistrat)",
            data="Score of 200 schools sampled by type. Schools of each type in the state: "
            "E 4421, H 755, M 1018.",
            arguments=data.api_strata,
            table="schools_by_type.csv",
            published={"mean": "662.29", "std_err": "9.4089"},
            source="Reference output of the R package survey 4.5 "
            "(tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey",
        )
    ],
    laws=[
        Law(
            "If every unit of the population is in the sample, `mean` is the plain average "
            "and `std_err` is 0.",
            _strata_census,
        ),
        Law(
            "With a single stratum, `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the "
            "variance (n - 1) of the sample.",
            _strata_single,
        ),
        Law(
            "If every stratum is sampled at the same rate, `mean` is the plain average of the "
            "sample.",
            _strata_proportional,
        ),
    ],
    sample=_strata,
)


def _clusters(rng):
    n = int(rng.integers(8, 25))
    sizes = rng.integers(2, 30, n)
    label = np.repeat(np.arange(100, 100 + n), sizes)
    y = rng.normal(600, 60, n)[label - 100] + rng.normal(0, 50, len(label))
    return y, label, int(rng.integers(3 * n, 12 * n))


def _clusters_of_one(f, rng):
    n, total = int(rng.integers(15, 50)), int(rng.integers(100, 500))
    y = rng.normal(50, 9, n)
    got = f(y, np.arange(n), total)
    return [
        (got["mean"], y.mean()),
        (got["std_err"], np.sqrt((1 - n / total) * y.var(ddof=1) / n)),
    ]


def _clusters_census(f, rng):
    y, label, _ = _clusters(rng)
    got = f(y, label, len(np.unique(label)))
    return [(got["mean"], y.mean()), (got["std_err"] + 1, 1.0)]


def _clusters_equal(f, rng):
    n, m = int(rng.integers(8, 20)), int(rng.integers(3, 12))
    total = int(rng.integers(60, 300))
    y = rng.normal(50, 9, (n, m)) + rng.normal(0, 6, (n, 1))
    means = y.mean(axis=1)
    got = f(y.ravel(), np.repeat(np.arange(n), m), total)
    return [
        (got["mean"], means.mean()),
        (got["std_err"], np.sqrt((1 - n / total) * means.var(ddof=1) / n)),
    ]


CLUSTER = Entry(
    title="Mean of a one-stage cluster sample",
    examples=[
        Example(
            name="Academic performance of California schools in 2000 (apiclus1)",
            data="Score of all 183 schools of 15 school districts, drawn from the 757 "
            "districts of the state.",
            arguments=data.api_clusters,
            table="schools_by_district.csv",
            published={"mean": "644.17", "std_err": "23.542"},
            source="Reference output of the R package survey 4.5 "
            "(tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey",
        )
    ],
    laws=[
        Law(
            "If every cluster has a single unit, `std_err` is sqrt((1 - n / N) s2 / n), where "
            "s2 is the variance (n - 1) of the units.",
            _clusters_of_one,
        ),
        Law(
            "If every cluster of the population is in the sample, `std_err` is 0.",
            _clusters_census,
        ),
        Law(
            "If all clusters have the same size, `mean` is the average of the cluster means "
            "and `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of "
            "the cluster means.",
            _clusters_equal,
        ),
    ],
    sample=_clusters,
)


def _post_strata(rng):
    y, label, total = _clusters(rng)
    kind = np.array(["primary", "secondary", "technical"])[rng.integers(0, 3, len(y))]
    kind[:3] = ["primary", "secondary", "technical"]
    y = y + 40 * (kind == "secondary") - 60 * (kind == "technical")
    sizes = rng.dirichlet([6, 3, 3]) * total * len(y) / len(np.unique(label))
    names = ["primary", "secondary", "technical"]
    return y, label, kind, total, {k: int(v) + 50 for k, v in zip(names, sizes)}


def _post_mean(f, rng):
    y, label, kind, total, sizes = _post_strata(rng)
    means = [y[kind == k].mean() for k in sizes]
    return [(f(y, label, kind, total, sizes)["mean"], np.average(means, weights=[*sizes.values()]))]


def _post_known(f, rng):
    y, label, kind, total, sizes = _post_strata(rng)
    value = {k: rng.uniform(100, 900) for k in sizes}
    one = f(y, label, kind, total, sizes)
    two = f(y + np.array([value[k] for k in kind]), label, kind, total, sizes)
    known = sum(sizes[k] * value[k] for k in sizes) / sum(sizes.values())
    return [(one["mean"] + known, two["mean"]), (one["std_err"], two["std_err"])]


def _post_single(f, rng):
    y, label, _, total, _ = _post_strata(rng)
    got = f(y, label, np.full(len(y), "all"), total, {"all": 5000})
    n = len(np.unique(label))
    sums = np.array([(y - y.mean())[label == c].sum() for c in np.unique(label)])
    error = np.sqrt((1 - n / total) * n / (n - 1) * np.sum(sums**2)) / len(y)
    return [(got["mean"], y.mean()), (got["std_err"], error)]


POST_STRATIFIED = Entry(
    title="Mean of a one-stage cluster sample, post-stratified",
    examples=[
        Example(
            name="Academic performance of California schools in 2000 (apiclus1)",
            data="Score of all 183 schools of 15 school districts, drawn from the 757 "
            "districts of the state, post-stratified by type of school. The state has 4,421 "
            "schools of type E, 755 of type H and 1,018 of type M.",
            arguments=data.api_post_strata,
            table="schools_by_district_and_type.csv",
            published={"mean": "642.31", "std_err": "23.921"},
            source="Reference output of the R package survey 4.5 "
            "(tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey",
        ),
        Example(
            name="Students of the same schools",
            data="The same sample. The totals are for the state: 6,194 schools times the mean.",
            arguments=lambda: data.api_post_strata("students"),
            table="schools_by_district_and_type.csv",
            published={"6194 `mean`": "3680893", "6194 `std_err`": "406293"},
            pick=lambda r: {
                "6194 `mean`": 6194 * r["mean"], "6194 `std_err`": 6194 * r["std_err"],
            },
            source="The same output.",
        ),
    ],
    laws=[
        Law(
            "`mean` is the average of the means of the sampled units of each post-stratum, "
            "weighted by the sizes of the post-strata in the population.",
            _post_mean,
        ),
        Law(
            "Adding to y a constant for each post-stratum adds to `mean` the population "
            "average of those constants and leaves `std_err` as it was.",
            _post_known,
        ),
        Law(
            "With a single post-stratum, `mean` is the average of the sampled units and "
            "`std_err` is sqrt((1 - n / N) n / (n - 1) S) / M, where S is the sum over the n "
            "clusters of the squared sum of the deviations of their units from the mean, and M "
            "is the number of sampled units.",
            _post_single,
        ),
    ],
    sample=_post_strata,
)


# --------------------------------------------------------------------------- regression


def _grouped(rng):
    g = int(rng.integers(12, 40))
    label = np.repeat(np.arange(g), rng.integers(3, 12, g))
    n = len(label)
    x = rng.normal(0, 1, g)[label] + rng.normal(0, 1, n)
    y = 1 + 0.5 * x + rng.normal(0, 1, g)[label] + rng.normal(0, 1, n)
    return y, np.column_stack([np.ones(n), x]), label


def _white(y, X):
    """White's robust standard errors with the factor N / (N - K)."""
    n, k = X.shape
    inverse = np.linalg.inv(X.T @ X)
    e = y - X @ (inverse @ X.T @ y)
    return np.sqrt(n / (n - k) * np.diag(inverse @ (X.T * e**2) @ X @ inverse))


def _firms():
    rows = data.petersen()
    return rows[:, 3], np.column_stack([np.ones(len(rows)), rows[:, 2]]), rows[:, 0]


def _years():
    y, X, _ = _firms()
    return y, X, data.petersen()[:, 1]


def _cluster_alone(f, rng):
    y, X, _ = _grouped(rng)
    return [(f(y, X, np.arange(len(y)))["std_err"], _white(y, X))]


def _cluster_constant(f, rng):
    g, m = int(rng.integers(8, 30)), int(rng.integers(2, 9))
    y = rng.normal(0, 1, (g, m)) + rng.normal(5, 1, (g, 1))
    got = f(y.ravel(), np.ones((g * m, 1)), np.repeat(np.arange(g), m))
    return [
        (got["coef"][0], y.mean()),
        (got["std_err"][0], y.mean(axis=1).std(ddof=1) / np.sqrt(g)),
    ]


def _cluster_shift(f, rng):
    y, X, label = _grouped(rng)
    one, two = f(y, X, label), f(3 * y + 2 * X[:, 1], X, label)
    return [(3 * one["coef"] + [0, 2], two["coef"]), (3 * one["std_err"], two["std_err"])]


OLS_CLUSTER = Entry(
    title="Least squares with standard errors clustered by group",
    examples=[
        Example(
            name="Petersen's test data, clustered by firm",
            data="5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).",
            arguments=_firms,
            table="petersen.csv",
            published={"coef": ["0.0297", "1.0348"], "std_err": ["0.0670", "0.0506"]},
            source="M. Petersen, Test data for programming standard errors, "
            "https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm",
        ),
        Example(
            name="Petersen's test data, clustered by year",
            data="The same rows and regression, clustered by year.",
            arguments=_years,
            table="petersen.csv",
            published={"coef": ["0.0297", "1.0348"], "std_err": ["0.0234", "0.0334"]},
            source="The same page.",
        ),
    ],
    laws=[
        Law(
            "If every observation is its own group, `std_err` is White's "
            "heteroskedasticity-robust standard error times sqrt(N / (N - K)).",
            _cluster_alone,
        ),
        Law(
            "Regressing on a constant alone, with groups of the same size, `std_err` is the "
            "standard deviation (G - 1) of the group means divided by sqrt(G).",
            _cluster_constant,
        ),
        Law(
            "Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the "
            "coefficient of x into a coef + b.",
            _cluster_shift,
        ),
    ],
    sample=_grouped,
)


def _two_ways(rng):
    a, b = int(rng.integers(12, 30)), int(rng.integers(8, 16))
    first, second = np.repeat(np.arange(a), b), np.tile(np.arange(b), a)
    # sometimes a pair of groups is missing and sometimes they are all there, with one row or with more
    keep = np.sort(rng.permutation(a * b)[: int(rng.choice([0.85, 1]) * a * b)])
    pair = np.repeat(np.arange(len(keep)), rng.integers(1, rng.choice([2, 4]), len(keep)))
    first, second, n = first[keep][pair], second[keep][pair], len(pair)
    x, e = (
        rng.normal(0, 1, a)[first] + rng.normal(0, 1, b)[second]
        + rng.normal(0, 1, len(keep))[pair] + rng.normal(0, 1, n)
        for _ in range(2)
    )
    return 1 + 0.5 * x + e, np.column_stack([np.ones(n), x]), first, second


def _firms_and_years():
    y, X, firm = _firms()
    return y, X, firm, data.petersen()[:, 1]


def _two_ways_swap(f, rng):
    y, X, first, second = _two_ways(rng)
    return _pairs(f(y, X, first, second), f(y, X, second, first))


def _two_ways_alone(f, rng):
    g, m = int(rng.integers(8, 30)), int(rng.integers(2, 9))
    y = rng.normal(0, 1, (g, m)) + rng.normal(5, 1, (g, 1))
    got = f(y.ravel(), np.ones((g * m, 1)), np.repeat(np.arange(g), m), np.arange(g * m))
    return [(got["std_err"][0], y.mean(axis=1).std(ddof=1) / np.sqrt(g))]


def _two_ways_table(f, rng):
    a, b = int(rng.integers(8, 25)), int(rng.integers(8, 25))
    y = 5 + rng.normal(0, 1, (a, 1)) + rng.normal(0, 1, (1, b)) + rng.normal(0, 1, (a, b))
    got = f(
        y.ravel(), np.ones((a * b, 1)), np.repeat(np.arange(a), b), np.tile(np.arange(b), a)
    )
    rows, columns = y.mean(axis=1).var(ddof=1) / a, y.mean(axis=0).var(ddof=1) / b
    return [(got["std_err"][0], np.sqrt(rows + columns - y.var(ddof=1) / (a * b)))]


def _two_ways_twice(f, rng):
    given = _two_ways(rng)
    one, two = f(*given), f(*(np.concatenate([values, values]) for values in given))
    n, k = given[1].shape
    factor = np.sqrt((2 * n - 1) / (2 * n - k) * (n - k) / (n - 1))
    return [(one["coef"], two["coef"]), (one["std_err"] * factor, two["std_err"])]


def _two_ways_shift(f, rng):
    y, X, first, second = _two_ways(rng)
    one, two = f(y, X, first, second), f(3 * y + 2 * X[:, 1], X, first, second)
    return [(3 * one["coef"] + [0, 2], two["coef"]), (3 * one["std_err"], two["std_err"])]


OLS_TWO_WAY_CLUSTER = Entry(
    title="Least squares with standard errors clustered in two ways",
    examples=[
        Example(
            name="Petersen's test data, clustered by firm and by year",
            data="5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).",
            arguments=_firms_and_years,
            table="petersen.csv",
            published={"coef": ["0.0297", "1.0348"], "std_err": ["0.0651", "0.0536"]},
            source="M. Petersen, Test data for programming standard errors, "
            "https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm",
        )
    ],
    laws=[
        Law("Exchanging the two groupings changes nothing.", _two_ways_swap),
        Law(
            "If the second grouping leaves every observation alone, the result is that of "
            "clustering by the first. Regressing on a constant alone, with groups of the same "
            "size, `std_err` is then the standard deviation (G - 1) of the group means divided "
            "by sqrt(G).",
            _two_ways_alone,
        ),
        Law(
            "Regressing on a constant alone a full table of A rows and B columns, grouped by "
            "row and by column, `std_err` is sqrt(sa / A + sb / B - s / (A B)), where sa, sb and "
            "s are the variances (n - 1) of the row means, of the column means and of all the "
            "values.",
            _two_ways_table,
        ),
        Law(
            "Entering every row twice, in the same groups, leaves `coef` as it was. `std_err` only "
            "changes by the square root of what (n - 1) / (n - k) changes, because the pairs of "
            "groups are the same ones, now with more rows.",
            _two_ways_twice,
        ),
        Law(
            "Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the "
            "coefficient of x into a coef + b.",
            _two_ways_shift,
        ),
    ],
    sample=_two_ways,
)


def _series(rng):
    n = int(rng.integers(40, 160))
    x, e = np.zeros(n), np.zeros(n)
    for t in range(1, n):
        x[t] = 0.6 * x[t - 1] + rng.normal()
        e[t] = 0.6 * e[t - 1] + rng.normal()
    return 1 + 0.5 * x + e, np.column_stack([np.ones(n), x]), int(rng.integers(2, 7))


def _idle():
    rows = data.idle2()
    return rows[:, 0], np.column_stack([np.ones(len(rows)), rows[:, 1]]), 3


def _nw_zero(f, rng):
    y, X, _ = _series(rng)
    return [(f(y, X, 0)["std_err"], _white(y, X))]


def _nw_reverse(f, rng):
    y, X, lags = _series(rng)
    return _pairs(f(y, X, lags), f(y[::-1], X[::-1], lags))


def _nw_constant(f, rng):
    y, _, _ = _series(rng)
    n, e = len(y), y - y.mean()
    c = [np.sum(e[j:] * e[: n - j]) for j in range(4)]
    total = c[0] + 2 * (0.75 * c[1] + 0.5 * c[2] + 0.25 * c[3])
    return [(f(y, np.ones((n, 1)), 3)["std_err"][0], np.sqrt(total / (n * (n - 1))))]


def _nw_shift(f, rng):
    y, X, lags = _series(rng)
    one, two = f(y, X, lags), f(3 * y + 2 * X[:, 1], X, lags)
    return [(3 * one["coef"] + [0, 2], two["coef"]), (3 * one["std_err"], two["std_err"])]


NEWEY_WEST = Entry(
    title="Least squares with Newey-West standard errors",
    examples=[
        Example(
            name="Computer usage (Stata's idle2), 3 lags",
            data="30 periods in time order. usr on a constant and idle (in that order).",
            arguments=_idle,
            table="idle2.csv",
            published={
                "coef": ["23.13483", "-0.2281501"], "std_err": ["6.327031", "0.0690927"],
            },
            source="Stata Time-Series Reference Manual, newey, example 2, "
            "https://www.stata.com/manuals/tsnewey.pdf",
        )
    ],
    laws=[
        Law(
            "With 0 lags, `std_err` is White's heteroskedasticity-robust standard error times "
            "sqrt(N / (N - K)).",
            _nw_zero,
        ),
        Law("Reversing the order of the periods changes nothing.", _nw_reverse),
        Law(
            "Regressing on a constant alone with 3 lags, `std_err` is sqrt((c0 + 2 (0.75 c1 + "
            "0.5 c2 + 0.25 c3)) / (N (N - 1))), where cj is the sum of e[t] e[t - j] and e are "
            "the deviations from the mean.",
            _nw_constant,
        ),
        Law(
            "Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the "
            "coefficient of x into a coef + b.",
            _nw_shift,
        ),
    ],
    sample=_series,
)


# --------------------------------------------------------------------------- insurance


def _triangle(rng):
    n = int(rng.integers(6, 11))
    growth = 2.2 * np.exp(-0.75 * np.arange(n - 1))
    out = np.full((n, n), np.nan)
    for i in range(n):
        out[i, 0] = rng.uniform(800, 5000)
        for k in range(n - 1 - i):
            out[i, k + 1] = out[i, k] * (1 + growth[k] * rng.normal(1, 0.25))
    return (np.round(out),)


def _mack_units(f, rng):
    (c,) = _triangle(rng)
    one, two = f(c), f(1000 * c)
    return [(1000 * one[name], two[name]) for name in one]


def _mack_regular(f, rng):
    n = int(rng.integers(5, 10))
    factors = np.sort(rng.uniform(1.01, 2.5, n - 1))[::-1]
    full = rng.uniform(800, 5000, (n, 1)) * np.cumprod(np.r_[1, factors])
    seen = np.where(np.add.outer(np.arange(n), np.arange(n)) < n, full, np.nan)
    got = f(seen)
    latest = np.array([full[i, n - 1 - i] for i in range(n)])
    size = full[:, -1].sum()
    return [
        (got["reserve"], full[:, -1] - latest),
        (1 + got["std_err"] / size, np.ones(n)),
        (1 + got["total_std_err"] / size, 1.0),
    ]


def _mack_by_hand(f, rng):
    (c,) = _triangle(rng)
    n = len(c)
    s = []
    for k in (n - 4, n - 3):
        start = c[: n - 1 - k, k]
        link = c[: n - 1 - k, k + 1] / start
        s.append(np.sum(start * (link - np.average(link, weights=start)) ** 2) / (n - 2 - k))
    last = min(s[1] ** 2 / s[0], s[0], s[1])
    before, after, latest = c[0, n - 2], c[0, n - 1], c[1, n - 2]
    got = f(c)
    return [
        (got["reserve"][1], latest * (after / before - 1)),
        (got["std_err"][1], np.sqrt(last * latest * (1 + latest / before))),
    ]


def _mack_total(f, rng):
    got = f(*_triangle(rng))
    low, high = np.sqrt(np.sum(got["std_err"] ** 2)), np.sum(got["std_err"])
    inside = low * (1 - 1e-9) <= got["total_std_err"] <= high * (1 + 1e-9)
    return [
        (float(inside), 1.0),
        (got["reserve"][0] + 1, 1.0),
        (got["std_err"][0] + 1, 1.0),
    ]


MACK = Entry(
    title="Chain-ladder reserves with Mack's standard errors",
    examples=[
        Example(
            name="Triangle of Taylor and Ashe (1983), in Mack's own article",
            data="Cumulative claims, one line per origin year: " + _lines(data.TAYLOR_ASHE)
            + ".",
            arguments=lambda: (data.square(data.TAYLOR_ASHE),),
            published={
                "`reserve` of years 2 to 10, in thousands":
                    ["95", "470", "710", "985", "1419", "2178", "3920", "4279", "4626"],
                "`std_err` of years 2 to 10, as a percentage of the reserve":
                    ["80", "26", "19", "27", "29", "26", "22", "23", "29"],
                "sum of all reserves, in thousands": "18681",
                "`total_std_err` as a percentage of that sum": "13",
            },
            pick=lambda r: {
                "`reserve` of years 2 to 10, in thousands": r["reserve"][1:] / 1000,
                "`std_err` of years 2 to 10, as a percentage of the reserve":
                    100 * r["std_err"][1:] / r["reserve"][1:],
                "sum of all reserves, in thousands": np.sum(r["reserve"]) / 1000,
                "`total_std_err` as a percentage of that sum":
                    100 * r["total_std_err"] / np.sum(r["reserve"]),
            },
            source="T. Mack (1993), Distribution-free calculation of the standard error of "
            "chain ladder reserve estimates, ASTIN Bulletin 23(2), tables 1 to 3, "
            "https://www.casact.org/library/astin/vol23no2/213.pdf",
        ),
        Example(
            name="Triangle of the Reinsurance Association of America",
            data="Cumulative claims, one line per origin year: " + _lines(data.RAA) + ".",
            arguments=lambda: (data.square(data.RAA),),
            published={
                "`reserve`": [
                    "0", "154", "617", "1636", "2747", "3649", "5435", "10907", "10650",
                    "16339",
                ],
                "`std_err`": [
                    "0", "206", "623", "747", "1469", "2002", "2209", "5358", "6333", "24566",
                ],
                "sum of all reserves": "52135.23",
                "`total_std_err`": "26909.01",
            },
            pick=lambda r: {
                "`reserve`": r["reserve"],
                "`std_err`": r["std_err"],
                "sum of all reserves": np.sum(r["reserve"]),
                "`total_std_err`": r["total_std_err"],
            },
            source="Guide of the R package ChainLadder, output of MackChainLadder(RAA, "
            'est.sigma = "Mack"), https://cran.r-project.org/web/packages/ChainLadder/'
            "vignettes/ChainLadder.html",
        ),
    ],
    laws=[
        Law(
            "Multiplying the triangle by a constant multiplies every output by it.",
            _mack_units,
        ),
        Law(
            "If every origin year develops by exactly the same factors, the reserves are exact "
            "and every standard error is 0.",
            _mack_regular,
        ),
        Law(
            "The second oldest year has one factor to go. With A and B the last two cells of "
            "the oldest year, C the latest cell of the second oldest and s the variance "
            "parameter of the last development year, its `reserve` is C (B / A - 1) and its "
            "`std_err` is sqrt(s C (1 + C / A)).",
            _mack_by_hand,
        ),
        Law(
            "The oldest year has `reserve` 0 and `std_err` 0. The other reserves share "
            "factors, so `total_std_err` lies between the square root of the sum of the "
            "squared `std_err` and their plain sum.",
            _mack_total,
        ),
    ],
    sample=_triangle,
)


def _one_year_two_factors(f, rng):
    # with four origin years every term can be written by hand
    (big,) = _triangle(rng)
    c = big[:4, :4].copy()
    c[np.add.outer(np.arange(4), np.arange(4)) > 3] = np.nan
    got = f(c)
    s = []
    for k in (0, 1):
        start, link = c[: 3 - k, k], c[: 3 - k, k + 1] / c[: 3 - k, k]
        s.append(np.sum(start * (link - np.average(link, weights=start)) ** 2) / (2 - k))
    s.append(min(s[1] ** 2 / s[0], s[0], s[1]))
    f1, f2 = c[:2, 2].sum() / c[:2, 1].sum(), c[0, 3] / c[0, 2]
    q1, q2 = s[1] / f1**2, s[2] / f2**2
    last = c[1, 2]
    third = q1 / c[2, 1] + q1 / c[:2, 1].sum() + last / (c[0, 2] + last) * q2 / c[0, 2]
    return [
        (got["std_err"][1], last * f2 * np.sqrt(q2 * (1 / last + 1 / c[0, 2]))),
        (got["std_err"][2], c[2, 1] * f1 * f2 * np.sqrt(third)),
    ]


ONE_YEAR = Entry(
    title="One-year risk of the chain-ladder reserves (Merz and Wuthrich)",
    examples=[
        Example(
            name="Triangle of Merz and Wuthrich (2008)",
            data="Cumulative claims, one line per origin year: " + _lines(data.MERZ_WUTHRICH)
            + ".",
            arguments=lambda: (data.square(data.MERZ_WUTHRICH),),
            published={
                "reserve": [
                    "0.000", "4377.670", "9347.477", "28392.406", "51444.021", "111811.123",
                    "187084.178", "411864.225", "1433505.008",
                ],
                "std_err": [
                    "0.0000", "566.1744", "1486.5603", "3923.0986", "9722.8598", "28442.6216",
                    "20954.2870", "28119.3180", "53320.8210",
                ],
                "total_std_err": "81080.5468",
            },
            source="M. Merz and M. V. Wuthrich (2008), Modelling the claims development result "
            "for solvency purposes, CAS E-Forum, Fall 2008, table 4, "
            "https://www.casact.org/pubs/forum/08fforum/21merz_wuetrich.pdf. The decimals are "
            "those of the R package ChainLadder, "
            "https://mages.github.io/ChainLadder/reference/CDR.html",
        )
    ],
    laws=[
        Law(
            "Multiplying the triangle by a constant multiplies every output by it.",
            _mack_units,
        ),
        Law(
            "If every origin year develops by exactly the same factors, the reserves are exact "
            "and every standard error is 0.",
            _mack_regular,
        ),
        Law(
            "In a triangle of four years, let f and s be the factors and variance parameters of "
            "Mack's method, and q = s / f**2. The second year has one step to go: its `std_err` "
            "is its ultimate times sqrt(q[2] (1 / C[1, 2] + 1 / C[0, 2])), as in Mack's method. "
            "The third has two: sqrt(q[1] (1 / C[2, 1] + 1 / (C[0, 1] + C[1, 1])) + w q[2] / "
            "C[0, 2]) times its ultimate, with w = C[1, 2] / (C[0, 2] + C[1, 2]). Rows and "
            "columns are counted from 0.",
            _one_year_two_factors,
        ),
        Law(
            "The oldest year has `reserve` 0 and `std_err` 0. The other reserves share "
            "factors, so `total_std_err` lies between the square root of the sum of the "
            "squared `std_err` and their plain sum.",
            _mack_total,
        ),
    ],
    sample=_triangle,
)


def _portfolio(rng):
    groups, periods = int(rng.integers(4, 12)), int(rng.integers(4, 13))
    size, wobble = rng.uniform(50, 900, (groups, 1)), rng.uniform(0.8, 1.2, (groups, periods))
    weight = np.round(size * wobble)
    level = rng.normal(1500, 250, (groups, 1))
    noise = rng.normal(0, 1, weight.shape) * 3500 / np.sqrt(weight)
    return np.round(level + noise, 1), weight


def _bs_units(f, rng):
    x, w = _portfolio(rng)
    one, two = f(x, w), f(10 * x, w)
    return _pairs(one, two, "credibility") + [
        (10 * one["collective"], two["collective"]),
        (10 * one["premium"], two["premium"]),
        (100 * one["within"], two["within"]),
        (100 * one["between"], two["between"]),
    ]


def _bs_weights(f, rng):
    x, w = _portfolio(rng)
    one, two = f(x, w), f(x, 5 * w)
    return _pairs(one, two, "collective", "between", "credibility", "premium") + [
        (5 * one["within"], two["within"])
    ]


def _bs_balance(f, rng):
    x, w = _portfolio(rng)
    return [(np.sum(w.sum(axis=1) * f(x, w)["premium"]), np.sum(w * x))]


def _bs_equal_weights(f, rng):
    groups, periods = int(rng.integers(4, 12)), int(rng.integers(4, 13))
    x = rng.normal(1500, 100, (groups, periods)) + 300 * np.arange(groups)[:, None]
    within = x.var(axis=1, ddof=1).mean()
    between = x.mean(axis=1).var(ddof=1) - within / periods
    got = f(x, np.ones_like(x))
    return [
        (got["within"], within),
        (got["between"], between),
        (got["collective"], x.mean()),
        (got["credibility"], np.full(groups, periods / (periods + within / between))),
    ]


BUHLMANN_STRAUB = Entry(
    title="Buhlmann-Straub credibility premiums",
    examples=[
        Example(
            name="Bodily injury claims in five states (Hachemeister, 1975)",
            data="Average claim, one line per state: " + _lines(data.STATE_RATIO)
            + ". Number of claims, one line per state: " + _lines(data.STATE_WEIGHT) + ".",
            arguments=lambda: (data.STATE_RATIO, data.STATE_WEIGHT),
            published={"collective": "1684", "between": "89639", "within": "139120026"},
            source="V. Goulet, Credibility theory features of actuar, section 4 (output of R), "
            "https://cran.r-project.org/web/packages/actuar/vignettes/credibility.pdf",
        )
    ],
    laws=[
        Law(
            "Multiplying the average claims by c multiplies `collective` and `premium` by c "
            "and both variances by c**2, and leaves `credibility` unchanged.",
            _bs_units,
        ),
        Law(
            "Multiplying every weight by c multiplies `within` by c and leaves the other "
            "outputs unchanged.",
            _bs_weights,
        ),
        Law(
            "The premiums collect what was paid: the sum over groups of volume times "
            "`premium` equals the sum of weight times average claim.",
            _bs_balance,
        ),
        Law(
            "With all weights equal to 1 and T periods, `within` is the average of the groups' "
            "variances (T - 1), `between` is the variance of the group means (groups - 1) "
            "minus within / T, and every `credibility` is T / (T + within / between).",
            _bs_equal_weights,
        ),
    ],
    sample=_portfolio,
)


# --------------------------------------------------------------------------- testing


def _p_values(rng):
    m = int(rng.integers(8, 40))
    strong = int(rng.integers(2, m // 2))
    p = np.concatenate([rng.beta(0.3, 12, strong), rng.random(m - strong)])
    return (p[rng.permutation(m)],)


def _bh_definition(f, rng):
    (p,) = _p_values(rng)
    adjusted, m, ordered = f(p)["adjusted"], len(p), np.sort(p)
    pairs = []
    for q in (0.01, 0.05, 0.10, 0.25):
        passing = [i for i in range(1, m + 1) if ordered[i - 1] <= q * i / m]
        limit = ordered[passing[-1] - 1] if passing else -1.0
        rejected = adjusted <= q * (1 + 1e-12)
        pairs.append((rejected.astype(float), (p <= limit).astype(float)))
    return pairs


def _bh_order(f, rng):
    (p,) = _p_values(rng)
    adjusted = f(p)["adjusted"]
    in_order = np.all(np.diff(adjusted[np.argsort(p)]) >= -1e-15)
    not_below = np.all(adjusted >= p - 1e-15)
    return [(float(in_order and not_below), 1.0), (adjusted.max(), p.max())]


def _bh_equal(f, rng):
    p = float(rng.uniform(0.01, 0.9))
    return [(f([p] * 9)["adjusted"], np.full(9, p)), (f([p])["adjusted"], [p])]


def _bh_shuffle(f, rng):
    (p,) = _p_values(rng)
    order = rng.permutation(len(p))
    return [(f(p)["adjusted"][order], f(p[order])["adjusted"])]


BH_COUNT = "hypotheses with `adjusted` <= 0.05"

BENJAMINI_HOCHBERG = Entry(
    title="Benjamini-Hochberg adjusted p-values",
    examples=[
        Example(
            name="The fifteen comparisons of the original article, section 3.2",
            data="p-values " + ", ".join(f"{p:.4f}" for p in data.FIFTEEN_P) + ".",
            arguments=lambda: (data.FIFTEEN_P,),
            published={BH_COUNT: "4"},
            pick=lambda r: {BH_COUNT: np.sum(np.asarray(r["adjusted"]) <= 0.05)},
            source="Y. Benjamini and Y. Hochberg (1995), Controlling the false discovery "
            "rate, J. R. Statist. Soc. B 57(1), p. 295: the four hypotheses with the smallest "
            "p-values are rejected at q = 0.05",
        )
    ],
    laws=[
        Law(
            "`adjusted` restates the rule of the article. Sort the m p-values, find the "
            "largest i with p(i) <= i q / m and reject the i smallest: those are exactly the "
            "hypotheses with `adjusted` <= q, for every q.",
            _bh_definition,
        ),
        Law(
            "`adjusted` keeps the order of the p-values, is never below them, and the largest "
            "p-value stays as it was.",
            _bh_order,
        ),
        Law("If all p-values are equal, `adjusted` returns them unchanged.", _bh_equal),
        Law("Reordering the input only reorders the output.", _bh_shuffle),
    ],
    sample=_p_values,
)


ENTRIES = {
    "kaplan_meier": KAPLAN_MEIER,
    "logrank_test": LOGRANK,
    "cox_regression": COX,
    "icc_agreement": ICC,
    "random_effects": RANDOM_EFFECTS,
    "mantel_haenszel": MANTEL_HAENSZEL,
    "stratified_mean": STRATIFIED,
    "cluster_mean": CLUSTER,
    "poststratified_mean": POST_STRATIFIED,
    "ols_cluster": OLS_CLUSTER,
    "ols_two_way_cluster": OLS_TWO_WAY_CLUSTER,
    "newey_west": NEWEY_WEST,
    "mack_chain_ladder": MACK,
    "one_year_reserve_risk": ONE_YEAR,
    "buhlmann_straub": BUHLMANN_STRAUB,
    "benjamini_hochberg": BENJAMINI_HOCHBERG,
}
