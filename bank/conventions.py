"""Where right answers part: the convention of each key, and others that are accepted too.

The others are computed here, apart from `methods/`. That is how the keys can print what they
give, and how a function that does not agree can be told what it does instead. Who follows
each one comes from the documentation of each program, or from running it
(`python -m bank.packages`).
"""

import dataclasses
import typing

import numpy as np
from scipy import integrate, optimize, stats


@dataclasses.dataclass
class Convention:
    """Another accepted way, which gives other numbers."""

    name: str                      # what it does
    who: str                       # who does it
    function: typing.Callable      # same arguments as the method; the outputs that it changes
    example: int = 0               # the published example on which the key prints its numbers
    apart: bool = False            # it can go with any of the others: the page does not ask for it


# --------------------------------------------------------------------------- survival


def _at_risk(time, event):
    """At each time with events: the time, the events and those at risk."""
    time, event = np.asarray(time, float), np.asarray(event)
    times = np.unique(time[event == 1])
    events = np.array([np.sum((time == t) & (event == 1)) for t in times])
    return times, events, np.array([np.sum(time >= t) for t in times])


def _km_log_error(time, event):
    _, d, n = _at_risk(time, event)
    with np.errstate(divide="ignore"):
        return {"std_err": np.sqrt(np.cumsum(d / (n * (n - d))))}


def _logrank_by_hand(time, event, group):
    group, first = np.asarray(group), min(group)
    times, d, n = _at_risk(time, event)
    in_first = np.array([np.sum((np.asarray(time) >= t) & (group == first)) for t in times])
    observed = np.sum((group == first) & (np.asarray(event) == 1))
    expected = np.sum(d * in_first / n)
    others = d.sum() - observed, d.sum() - expected
    statistic = (observed - expected) ** 2 / expected + (others[0] - others[1]) ** 2 / others[1]
    return {"statistic": statistic, "p_value": stats.chi2.sf(statistic, 1)}


def _cox(terms):
    """Fits a Cox model whose log-likelihood is the sum of `terms` over the event times."""

    def fit(time, event, X):
        time, event, X = np.asarray(time, float), np.asarray(event), np.asarray(X, float)
        X = (X if X.ndim == 2 else X[:, None]) - X.mean(axis=0)
        moments = [
            (X[(time == t) & (event == 1)], X[(time >= t) & ~((time == t) & (event == 1))])
            for t in np.unique(time[event == 1])
        ]

        def minus(beta):
            return -sum(terms(died @ beta, stayed @ beta) for died, stayed in moments)

        zero = np.zeros(X.shape[1])
        step = 1e-4 * np.eye(len(zero))

        def slope(beta):
            return np.array([minus(beta + a) - minus(beta - a) for a in step]) / 2e-4

        def curvature(beta):
            return np.array([
                [
                    (minus(beta + a + b) - minus(beta + a - b) - minus(beta - a + b)
                     + minus(beta - a - b)) / 4e-8
                    for b in step
                ]
                for a in step
            ])

        beta = optimize.minimize(minus, zero, method="BFGS").x
        for _ in range(2):  # where BFGS stops depends on the machine; two steps of Newton undo it
            beta = beta - np.linalg.solve(curvature(beta), slope(beta))
        return {
            "coef": beta, "std_err": np.sqrt(np.diag(np.linalg.inv(curvature(beta)))),
            "lr_statistic": 2 * (minus(zero) - minus(beta)),
        }

    return fit


def _breslow(died, stayed):
    return died.sum() - len(died) * np.log(np.exp(died).sum() + np.exp(stayed).sum())


def _discrete(died, stayed):
    """The chance that these died, among all the groups of their size at risk (Cox, 1972)."""
    ways = np.zeros(len(died) + 1)       # sums over the groups of 0, 1, 2... subjects
    ways[0] = 1
    for weight in np.exp(np.concatenate([died, stayed])):
        ways[1:] += weight * ways[:-1]
    return died.sum() - np.log(ways[-1])


def _marginal(died, stayed):
    """The chance of any order among those who died together, as if time had been finer."""
    rate = np.exp(died) / np.exp(stayed).sum() if len(stayed) else None
    if rate is None:
        return 0.0
    return np.log(integrate.quad(
        lambda t: np.prod(-np.expm1(-rate * t)) * np.exp(-t), 0, np.inf, epsabs=1e-13
    )[0])


# ------------------------------------------------------------------- agreement, pooling


def _mean_squares(ratings):
    x = np.asarray(ratings, float)
    n, k = x.shape
    rows, columns, mean = x.mean(axis=1), x.mean(axis=0), x.mean()
    between = k * np.sum((rows - mean) ** 2) / (n - 1)
    within = np.sum((x - rows[:, None]) ** 2) / (n * (k - 1))
    error = np.sum((x - rows[:, None] - columns + mean) ** 2) / ((n - 1) * (k - 1))
    return k, between, within, error


def _icc_one_way(ratings):
    k, between, within, _ = _mean_squares(ratings)
    return {
        "single": (between - within) / (between + (k - 1) * within),
        "average": (between - within) / between,
    }


def _icc_consistency(ratings):
    k, between, _, error = _mean_squares(ratings)
    return {
        "single": (between - error) / (between + (k - 1) * error),
        "average": (between - error) / between,
    }


def _pooled(estimate, variance, tau2):
    y, w = np.asarray(estimate, float), 1 / (np.asarray(variance, float) + tau2)
    return {"mean": np.sum(w * y) / np.sum(w), "std_err": np.sqrt(1 / np.sum(w)), "tau2": tau2}


def _meta_reml(estimate, variance):
    y, v = np.asarray(estimate, float), np.asarray(variance, float)

    def minus(tau2):
        w = 1 / (v + tau2)
        mean = np.sum(w * y) / np.sum(w)
        return (np.sum(np.log(v + tau2)) + np.log(np.sum(w)) + np.sum(w * (y - mean) ** 2)) / 2

    top = 10 * np.var(y, ddof=1) + v.max()
    best = optimize.minimize_scalar(
        minus, bounds=(0, top), method="bounded", options={"xatol": 1e-12}
    )
    return _pooled(y, v, best.x if best.fun < minus(0.0) else 0.0)


def _meta_paule_mandel(estimate, variance):
    y, v = np.asarray(estimate, float), np.asarray(variance, float)

    def excess(tau2):
        w = 1 / (v + tau2)
        return np.sum(w * (y - np.sum(w * y) / np.sum(w)) ** 2) - (len(y) - 1)

    top = 10 * np.var(y, ddof=1) + v.max()
    return _pooled(y, v, optimize.brentq(excess, 0, top, xtol=1e-14) if excess(0) > 0 else 0.0)


def _meta_hartung_knapp(estimate, variance):
    y, v = np.asarray(estimate, float), np.asarray(variance, float)
    w, left = 1 / v, len(y) - 1
    q = np.sum(w * (y - np.sum(w * y) / np.sum(w)) ** 2)
    pooled = _pooled(y, v, max(0.0, (q - left) / (np.sum(w) - np.sum(w**2) / np.sum(w))))
    w = 1 / (v + pooled["tau2"])
    spread = np.sum(w * (y - pooled["mean"]) ** 2) / left
    return {**pooled, "std_err": np.sqrt(spread / np.sum(w))}


def _odds_the_other_way(tables):
    x = np.asarray(tables, float)[:, ::-1, :]
    (a, b), (c, d) = x[:, 0].T, x[:, 1].T
    n = x.sum(axis=(1, 2))
    p, q, r, s = (a + d) / n, (b + c) / n, a * d / n, b * c / n
    ratio = r.sum() / s.sum()
    error = np.sqrt(
        np.sum(p * r) / (2 * r.sum() ** 2)
        + np.sum(p * s + q * r) / (2 * r.sum() * s.sum())
        + np.sum(q * s) / (2 * s.sum() ** 2)
    )
    ends = ratio * np.exp(stats.norm.ppf([0.025, 0.975]) * error)
    return {"odds_ratio": ratio, "ci_low": ends[0], "ci_high": ends[1]}


# ----------------------------------------------------------------------------- surveys


def _between_clusters(score, cluster):
    """The variance of a total, from the sums of `score` by cluster, with replacement."""
    totals = np.array([score[cluster == c].sum() for c in np.unique(cluster)])
    return len(totals) * np.var(totals, ddof=1)


def _stratified_no_fpc(y, stratum, stratum_size):
    y, stratum = np.asarray(y, float), np.asarray(stratum)
    size = sum(stratum_size.values())
    parts = [
        (total / size) ** 2 * np.var(y[stratum == k], ddof=1) / np.sum(stratum == k)
        for k, total in stratum_size.items()
    ]
    return {"std_err": np.sqrt(np.sum(parts))}


def _cluster_no_fpc(y, cluster, clusters_in_population):
    y = np.asarray(y, float)
    return {"std_err": np.sqrt(_between_clusters((y - y.mean()) / len(y), np.asarray(cluster)))}


def _post_strata(around_the_whole=False, fpc=True, adjusted=True):
    """The error of a post-stratified mean, from deviations around one mean or another.

    The deviations are weighted as the sample is after adjusting it, or as it was before.
    """

    def error(y, cluster, group, clusters_in_population, group_size):
        y, cluster, group = np.asarray(y, float), np.asarray(cluster), np.asarray(group)
        share = {k: size / sum(group_size.values()) for k, size in group_size.items()}
        means = {k: y[group == k].mean() for k in group_size}
        whole = sum(share[k] * means[k] for k in means)
        score = np.zeros(len(y))
        sampled = len(np.unique(cluster)) / clusters_in_population
        before = 1 / sampled / sum(group_size.values())
        for k in group_size:
            mine = group == k
            center = whole if around_the_whole else means[k]
            weight = share[k] / mine.sum() if adjusted else before
            score[mine] = weight * (y[mine] - center)
        correction = 1 - sampled if fpc else 1
        return {"std_err": np.sqrt(correction * _between_clusters(score, cluster))}

    return error


# -------------------------------------------------------------------------- regression


def _sandwich(X, middle):
    bread = np.linalg.inv(X.T @ X)
    return np.sqrt(np.diag(bread @ middle @ bread))


def _scores(y, X):
    y, X = np.asarray(y, float), np.asarray(X, float)
    return X, X * (y - X @ np.linalg.lstsq(X, y, rcond=None)[0])[:, None]


def _by_group(scores, group):
    sums = np.array([scores[group == g].sum(axis=0) for g in np.unique(group)])
    return sums.T @ sums, len(sums)


def _cluster_plain(y, X, cluster):
    X, scores = _scores(y, X)
    return {"std_err": _sandwich(X, _by_group(scores, np.asarray(cluster))[0])}


def _two_way(factor):
    def error(y, X, first, second):
        X, scores = _scores(y, X)
        both = np.unique(np.column_stack([first, second]), axis=0, return_inverse=True)[1]
        parts = [_by_group(scores, np.ravel(np.asarray(g))) for g in (first, second, both)]
        n, k = X.shape
        middle = parts[0][0] + parts[1][0] - parts[2][0]
        groups = min(parts[0][1], parts[1][1])
        scale = groups / (groups - 1) * (n - 1) / (n - k) if factor else 1
        return {"std_err": _sandwich(X, scale * middle)}

    return error


def _bartlett(scores, lags):
    middle = scores.T @ scores
    for j in range(1, lags + 1):
        cross = scores[j:].T @ scores[:-j]
        middle = middle + (1 - j / (lags + 1)) * (cross + cross.T)
    return middle


def _newey_plain(y, X, lags):
    X, scores = _scores(y, X)
    return {"std_err": _sandwich(X, _bartlett(scores, lags))}


def _newey_whitened(y, X, lags):
    """What each period inherits from the one before is taken out first, and put back at the end."""
    X, scores = _scores(y, X)
    inherits = np.linalg.lstsq(scores[:-1], scores[1:], rcond=None)[0].T
    middle = _bartlett(scores[1:] - scores[:-1] @ inherits.T, lags)
    back = np.linalg.inv(np.eye(X.shape[1]) - inherits)
    return {"std_err": _sandwich(X, back @ middle @ back.T)}


# --------------------------------------------------------------------------- insurance


def _triangle(triangle):
    """Factors, variance parameters (the last one missing), volumes, latest cells, ultimates."""
    c = np.asarray(triangle, float)
    n = len(c)
    volume = np.array([c[: n - 1 - k, k].sum() for k in range(n - 1)])
    factor = np.array([c[: n - 1 - k, k + 1].sum() for k in range(n - 1)]) / volume
    sigma2 = np.array([
        np.sum(c[: n - 1 - k, k] * (c[: n - 1 - k, k + 1] / c[: n - 1 - k, k] - factor[k]) ** 2)
        / (n - 2 - k)
        for k in range(n - 2)
    ])
    latest = np.array([c[i, n - 1 - i] for i in range(n)])
    ultimate = np.array([latest[i] * np.prod(factor[n - 1 - i:]) for i in range(n)])
    return factor, sigma2, volume, latest, ultimate


def _log_linear(sigma2):
    """The variance parameters, the last one from a straight line through their logarithms."""
    use = np.flatnonzero(sigma2 > 0)
    slope, start = np.polyfit(use, np.log(sigma2[use]), 1)
    return np.append(sigma2, np.exp(start + slope * len(sigma2)))


def _mack_log_linear(triangle):
    factor, sigma2, volume, latest, ultimate = _triangle(triangle)
    n, ratio = len(ultimate), _log_linear(sigma2) / factor**2
    own, shared = np.zeros(n), np.zeros(n)
    for i in range(1, n):
        steps = np.arange(n - 1 - i, n - 1)
        cells = latest[i] * np.cumprod(np.append(1, factor[steps]))[:-1]
        shared[i] = np.sum(ratio[steps] / volume[steps])
        own[i] = np.sum(ratio[steps] / cells) + shared[i]
    total = np.sum(ultimate**2 * own)
    total += 2 * sum(ultimate[i] * ultimate[i + 1:].sum() * shared[i] for i in range(1, n))
    return {
        "reserve": ultimate - latest, "std_err": ultimate * np.sqrt(own),
        "total_std_err": np.sqrt(total),
    }


def _one_year_log_linear(triangle):
    factor, sigma2, volume, latest, ultimate = _triangle(triangle)
    n, ratio = len(ultimate), _log_linear(sigma2) / factor**2
    newest = latest[::-1][:-1]                    # the cell that joins each volume next year
    share = newest / (volume + newest)
    own, shared = np.zeros(n), np.zeros(n)
    for i in range(1, n):
        k = n - 1 - i
        shared[i] = ratio[k] / volume[k] + np.sum((share * ratio / volume)[k + 1:])
        own[i] = ratio[k] / newest[k] + shared[i]
    total = np.sum(ultimate**2 * own)
    total += 2 * sum(ultimate[i] * ultimate[i + 1:].sum() * shared[i] for i in range(1, n))
    return {
        "reserve": ultimate - latest, "std_err": ultimate * np.sqrt(own),
        "total_std_err": np.sqrt(total),
    }


def _credibility(ratio, weight):
    """Volumes, averages and the unbiased estimators of the variances."""
    x, w = np.asarray(ratio, float), np.asarray(weight, float)
    volume = w.sum(axis=1)
    average = (w * x).sum(axis=1) / volume
    within = np.sum(w * (x - average[:, None]) ** 2) / (x.shape[0] * (x.shape[1] - 1))
    overall = np.sum(volume * average) / volume.sum()
    spread = np.sum(volume * (average - overall) ** 2) - (len(volume) - 1) * within
    between = max(0.0, spread / (volume.sum() - np.sum(volume**2) / volume.sum()))
    return volume, average, within, between, overall


def _collective_by_volume(ratio, weight):
    volume, average, within, between, overall = _credibility(ratio, weight)
    z = volume * between / (volume * between + within)
    return {
        "collective": overall, "within": within, "between": between, "credibility": z,
        "premium": z * average + (1 - z) * overall,
    }


def _between_by_iteration(ratio, weight):
    volume, average, within, between, overall = _credibility(ratio, weight)
    z, collective = np.zeros(len(volume)), overall
    for _ in range(10_000):
        if between <= 0:
            between, z, collective = 0.0, np.zeros(len(volume)), overall
            break
        z = volume * between / (volume * between + within)
        collective = np.sum(z * average) / np.sum(z)
        new = np.sum(z * (average - collective) ** 2) / (len(volume) - 1)
        done = abs(new - between) <= 1e-12 * between
        between = new
        if done:
            break
    return {
        "collective": collective, "within": within, "between": between, "credibility": z,
        "premium": z * average + (1 - z) * collective,
    }


# ---------------------------------------------------------------------- many comparisons


def _any_dependence(p):
    p = np.asarray(p, float)
    m, order = len(p), np.argsort(p)
    raised = p[order] * m * np.sum(1 / np.arange(1, m + 1)) / np.arange(1, m + 1)
    adjusted = np.empty(m)
    adjusted[order] = np.minimum(1, np.minimum.accumulate(raised[::-1])[::-1])
    return {"adjusted": adjusted}


FOLLOWS = {
    "kaplan_meier":
        "The error is that of the curve itself, by Greenwood's formula, as Stata and the "
        "`summary` of R print it.",
    "logrank_test":
        "The variance is the hypergeometric one, as in R, SAS, lifelines, statsmodels and "
        "scikit-survival.",
    "cox_regression":
        "Efron's way with ties, as R and lifelines do unless told otherwise.",
    "icc_agreement":
        "Two ways and absolute agreement, ICC(2,1) and ICC(2,k) of Shrout and Fleiss, as Stata "
        "does unless told otherwise. The raters stand for all raters, and one who always "
        "scores higher disagrees.",
    "random_effects":
        "The variance between studies of DerSimonian and Laird.",
    "mantel_haenszel":
        "The odds ratio of Mantel and Haenszel with the interval of Robins, Breslow and "
        "Greenland, as in R and statsmodels. Above one, the first column does more of what is in "
        "the first row.",
    "stratified_mean":
        "With the correction for having sampled much of the population.",
    "cluster_mean":
        "The mean is the sum of what was seen over the number of units, and its error comes "
        "from the clusters, with the correction for having sampled much of the population.",
    "poststratified_mean":
        "The error comes from the deviations around the mean of each post-stratum, with the "
        "correction for having sampled much of the population, as in the R package survey.",
    "ols_cluster":
        "With the factor G / (G - 1) (N - 1) / (N - K), as in Stata, in statsmodels and in the R "
        "package sandwich.",
    "ols_two_way_cluster":
        "The variance by the first grouping, plus that by the second, minus that by both at "
        "once, each with its own factor G / (G - 1) (N - 1) / (N - K), as in `regress` of Stata "
        "since version 18, in `cluster2` of Petersen and in statsmodels.",
    "newey_west":
        "The weights of Bartlett, the lags that it is given and the factor N / (N - K), as "
        "`newey` in Stata.",
    "mack_chain_ladder":
        "The last variance parameter by Mack's own rule, the smallest of three.",
    "one_year_reserve_risk":
        "The error of estimating the factors is in it, and the last variance parameter comes "
        "from Mack's own rule, the smallest of three. The terms of higher order are left out, as in "
        "the article: with them, the total of the example changes from the seventh digit on.",
    "buhlmann_straub":
        "The unbiased estimators of the variances, and a collective premium weighted by "
        "credibility, as the R package actuar does unless told otherwise.",
    "benjamini_hochberg":
        "The adjusted p-value is the smallest q at which the rule of the article rejects, as in "
        "R, scipy and statsmodels.",
}

CONVENTIONS = {
    "kaplan_meier": [
        Convention(
            "The error of the logarithm of the curve, and not of the curve",
            "`survfit` of R keeps it in `std.err`, and its `summary` prints that of the curve.",
            _km_log_error,
        ),
    ],
    "logrank_test": [
        Convention(
            "The short form for hand calculation, the sum of (observed - expected)**2 / expected "
            "over the groups",
            "Textbooks use it because it is quick. R prints its two terms next to the statistic.",
            _logrank_by_hand,
        ),
    ],
    "cox_regression": [
        Convention(
            "Breslow's way with ties",
            "Stata, SAS, statsmodels and scikit-survival do it, unless told otherwise.",
            _cox(_breslow),
        ),
        Convention(
            "Cox's own way with ties, for time that comes in steps",
            "It is `ties = \"exact\"` in R, `exactp` in Stata and `TIES=DISCRETE` in SAS.",
            _cox(_discrete),
        ),
        Convention(
            "Every order of those who are tied counts",
            "It is `exactm` in Stata and `TIES=EXACT` in SAS.",
            _cox(_marginal),
        ),
    ],
    "icc_agreement": [
        Convention(
            "Consistency, ICC(3,1) and ICC(3,k): it forgives a rater who always scores higher",
            "SPSS does it, unless told otherwise. It is the option `consistency` in Stata.",
            _icc_consistency,
        ),
        Convention(
            "One way, ICC(1,1) and ICC(1,k): each subject has other raters",
            "`icc` of the R package irr does it, unless told otherwise.",
            _icc_one_way,
        ),
    ],
    "random_effects": [
        Convention(
            "Restricted maximum likelihood for the variance between studies",
            "metafor in R and `meta` in Stata do it, unless told otherwise.",
            _meta_reml,
        ),
        Convention(
            "The variance between studies of Paule and Mandel",
            "statsmodels does it, unless told otherwise.",
            _meta_paule_mandel,
        ),
        Convention(
            "The error of Hartung and Knapp, from how far the studies fall from the average",
            "PyMARE does it, unless told otherwise. It goes with any variance between studies, and "
            "here with that of this key: `test = \"knha\"` in metafor, `se(khartung)` in Stata, and "
            "`sd_eff_w_re_hksj` in what statsmodels returns. Its interval takes the t distribution, "
            "with one degree of freedom less than the number of studies.",
            _meta_hartung_knapp, apart=True,
        ),
    ],
    "mantel_haenszel": [
        Convention(
            "The groups compared the other way round",
            "It happens when the rows or the columns come in the other order.",
            _odds_the_other_way,
        ),
    ],
    "stratified_mean": [
        Convention(
            "No correction for having sampled much of the population",
            "Survey programs do it when nobody tells them the size of the strata.",
            _stratified_no_fpc,
        ),
    ],
    "cluster_mean": [
        Convention(
            "No correction for having sampled much of the population",
            "Survey programs do it when nobody tells them how many clusters there are.",
            _cluster_no_fpc,
        ),
    ],
    "poststratified_mean": [
        Convention(
            "The new weights taken for the weights of the design",
            "It happens when a program gets the weights and not the post-strata.",
            _post_strata(around_the_whole=True),
        ),
        Convention(
            "No correction for having sampled much of the population",
            "Survey programs do it when nobody tells them how many clusters there are.",
            _post_strata(fpc=False),
        ),
        Convention(
            "The deviations keep the weights that the sample had before it was adjusted",
            "It is in textbooks (Särndal, Swensson and Wretman, 1992, expression 7.9.9), and it "
            "does worse when the sample came out uneven (Valliant, 2004).",
            _post_strata(adjusted=False),
        ),
    ],
    "ols_cluster": [
        Convention(
            "No factor for few groups",
            "linearmodels does it, and so does `ivreg2` in Stata, unless told otherwise.",
            _cluster_plain, example=1,
        ),
    ],
    "ols_two_way_cluster": [
        Convention(
            "One factor for the three parts, that of the grouping with fewer groups",
            "`reghdfe` in Stata does it. fixest in R and pyfixest do it too, unless told "
            "otherwise.",
            _two_way(factor=True),
        ),
        Convention(
            "No factor for few groups",
            "linearmodels does it, and so does `ivreg2` in Stata, unless told otherwise.",
            _two_way(factor=False),
        ),
    ],
    "newey_west": [
        Convention(
            "No factor N / (N - K)",
            "statsmodels and linearmodels do it, unless told otherwise.",
            _newey_plain,
        ),
        Convention(
            "What each period inherits from the one before is taken out first, and no factor",
            "`NeweyWest` of the R package sandwich does it, unless told otherwise. If nobody gives "
            "it the lags, it also picks them.",
            _newey_whitened,
        ),
    ],
    "mack_chain_ladder": [
        Convention(
            "The last variance parameter from a straight line through the logarithms of the others",
            "ChainLadder in R and chainladder in Python do it, unless told otherwise.",
            _mack_log_linear, example=1,
        ),
    ],
    "one_year_reserve_risk": [
        Convention(
            "The last variance parameter from a straight line through the logarithms of the others",
            "`CDR` of the R package ChainLadder does it, unless `MackChainLadder` was told "
            "otherwise.",
            _one_year_log_linear,
        ),
    ],
    "buhlmann_straub": [
        Convention(
            "A collective premium weighted by volume, and not by credibility",
            "The open textbook Loss Data Analytics starts with it. The premiums then do not add up "
            "to what was paid.",
            _collective_by_volume,
        ),
        Convention(
            "The variance between groups by iteration (Bichsel and Straub)",
            "It is `method = \"iterative\"` in the R package actuar.",
            _between_by_iteration,
        ),
    ],
    "benjamini_hochberg": [
        Convention(
            "The procedure of Benjamini and Yekutieli, for tests that depend on one another in "
            "any way",
            "It is `BY` in `p.adjust` of R and `fdr_by` in statsmodels.",
            _any_dependence,
        ),
    ],
}
