"""What to write in each program to get the number of each convention.

    python -m bank.options           keys/options.csv
    python -m bank.options --run     runs what is Python there, and checks it
    Rscript r/options.R              the same with what is R

To run a row is to call the package on the published examples and see which convention gives its
number. The rows of Stata, SAS and SPSS come from their manuals, and those of the commands that
people write for Stata from their help or their code: we do not have those programs.
"""

import csv
import pathlib
import sys
import warnings

import numpy as np

from .check import call, load
from .conventions import CONVENTIONS
from .entries import ENTRIES

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "keys" / "options.csv"
COLUMNS = ["method", "program", "language", "call", "add", "follows", "source"]

# ----- the convention of each key in a few words; the others have their name in CONVENTIONS

OWN = {
    "cox_regression": "Efron's way with ties",
    "icc_agreement": "Two ways and absolute agreement, ICC(2,1) and ICC(2,k)",
    "random_effects": "The variance between studies of DerSimonian and Laird",
    "ols_cluster": "The factor G / (G - 1) (N - 1) / (N - K)",
    "ols_two_way_cluster": "Each part of the variance with its own factor",
    "newey_west": "The factor N / (N - K)",
    "mack_chain_ladder": "The last variance parameter by Mack's own rule",
    "one_year_reserve_risk": "The last variance parameter by Mack's own rule",
    "buhlmann_straub": "A collective premium weighted by credibility, and unbiased variances",
}

# ----- the answers to "which one does it follow?", with the convention of each: None for the one
# ----- of the key, or a place in CONVENTIONS

LABELS = {
    "cox_regression": {"Efron": None, "Breslow": 0, "exact": 1},
    "icc_agreement": {"absolute agreement": None, "consistency": 0, "one way": 1},
    "random_effects": {"DerSimonian-Laird": None, "REML": 0, "Paule-Mandel": 1},
    "ols_cluster": {"yes": None, "no": 0},
    "ols_two_way_cluster": {"one for each": None, "the same": 0, "none": 1},
    "newey_west": {"factor": None, "nothing": 0, "whitening": 1},
    "mack_chain_ladder": {"Mack's rule": None, "log-linear": 0},
    "one_year_reserve_risk": {"Mack's rule": None, "log-linear": 0},
    "buhlmann_straub": {"credibility": None, "volume": 0},
}

SAS = "https://support.sas.com/documentation/onlinedoc/stat/131/phreg.pdf, option TIES="
SPSS = ("https://public.dhe.ibm.com/software/analytics/spss/support/Stats/Docs/Statistics/"
        "Articles/whichicc.htm")
STATA = "https://www.stata.com/manuals/{}.pdf"
# we do not have Stata, and the authors of StatsPAI do: what these commands gave them is in stata18/
STATA_18 = "https://github.com/JuanTorres29/answer-key/tree/main/stata18"
IN_STATA_18 = {
    "ols_cluster": ["regress"],
    "ols_two_way_cluster": ["regress", "reghdfe", "ivreg2"],
    "newey_west": ["newey"],
}
CLUSTER2 = "https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/se_programming.htm"
CGMREG = "https://cameron.econ.ucdavis.edu/research/cgmreg.ado"
IVREG2 = "http://fmwww.bc.edu/repec/bocode/i/ivreg2.sthlp, small sample corrections"
REGHDFE = ("https://github.com/sergiocorreia/reghdfe/blob/29b2b203f534413369d675d0c0f674d61291f536"
           "/current-code/Regression.mata#L477-L484")

# ----- what a program does by default: method, program, call, answer, and where it says so. When
# ----- the last one is missing, we ran it: `results/packages.csv` and `results/packages_r.csv`.

DEFAULTS = [
    ("cox_regression", "survival", "coxph(Surv(time, event) ~ x)", "Efron"),
    ("cox_regression", "lifelines", 'CoxPHFitter().fit(table, "time", "event")', "Efron"),
    ("cox_regression", "statsmodels", "PHReg(time, x, status=event).fit()", "Breslow"),
    ("cox_regression", "scikit-survival", "CoxPHSurvivalAnalysis().fit(X, y)", "Breslow"),
    ("cox_regression", "SAS", "PROC PHREG; MODEL time*event(0) = x;", "Breslow", SAS),
    ("cox_regression", "Stata", "stcox x", "Breslow", STATA.format("ststcox")),
    ("icc_agreement", "irr", "icc(ratings)", "one way"),
    ("icc_agreement", "Stata", "icc score subject judge", "absolute agreement",
     STATA.format("ricc")),
    ("icc_agreement", "SPSS", "RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC.", "consistency", SPSS),
    ("random_effects", "metafor", "rma(yi, vi)", "REML"),
    ("random_effects", "statsmodels", "combine_effects(effect, variance)", "Paule-Mandel"),
    ("random_effects", "Stata", "meta summarize", "REML", STATA.format("metametasummarize")),
    ("ols_cluster", "sandwich", "vcovCL(fit, cluster = g)", "yes"),
    ("ols_cluster", "fixest", "feols(y ~ x, data, cluster = ~g)", "yes"),
    ("ols_cluster", "statsmodels",
     'OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g})', "yes"),
    ("ols_cluster", "linearmodels",
     'IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g)', "no"),
    ("ols_two_way_cluster", "sandwich", "vcovCL(fit, cluster = data.frame(g, h))",
     "one for each"),
    ("ols_two_way_cluster", "fixest", "feols(y ~ x, data, cluster = ~g + h)", "the same"),
    ("ols_two_way_cluster", "statsmodels",
     'OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g_and_h})', "one for each"),
    ("ols_two_way_cluster", "linearmodels",
     'IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g_and_h)', "none"),
    ("ols_two_way_cluster", "pyfixest", 'feols("y ~ x", data, vcov={"CRV1": "g + h"})',
     "the same"),
    ("newey_west", "sandwich", "NeweyWest(fit, lag = 3)", "whitening"),
    ("newey_west", "statsmodels", 'OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})',
     "nothing"),
    ("newey_west", "linearmodels",
     'IV2SLS(y, X, None, None).fit(cov_type="kernel", bandwidth=3)', "nothing"),
    ("newey_west", "Stata", "newey y x, lag(3)", "factor", STATA.format("tsnewey")),
    ("mack_chain_ladder", "ChainLadder", "MackChainLadder(triangle)", "log-linear"),
    ("mack_chain_ladder", "chainladder",
     "MackChainladder().fit(Development().fit_transform(triangle))", "log-linear"),
    ("one_year_reserve_risk", "ChainLadder", "CDR(MackChainLadder(triangle))", "log-linear"),
    ("buhlmann_straub", "actuar", "cm(~group, data, ratios = r1:r12, weights = w1:w12)",
     "credibility"),
]

# ----- the same, for what people use in Stata to cluster the errors. It came after the questions
# ----- of `questions.py` had been asked, so no question is about it.

LATER = [
    ("ols_cluster", "Stata", "regress y x, vce(cluster g)", "yes",
     STATA.format("rregress") + ", formula 6"),
    ("ols_cluster", "reghdfe", "reghdfe y x, vce(cluster g)", "yes", REGHDFE),
    ("ols_cluster", "ivreg2", "ivreg2 y x, cluster(g)", "no", IVREG2),
    ("ols_two_way_cluster", "Stata", "regress y x, vce(cluster g h)", "one for each",
     STATA.format("rregress") + ", formulas 6 and 13"),
    ("ols_two_way_cluster", "cluster2", "cluster2 y x, fcluster(g) tcluster(h)", "one for each",
     CLUSTER2),
    ("ols_two_way_cluster", "cgmreg", "cgmreg y x, cluster(g h)", "one for each", CGMREG),
    ("ols_two_way_cluster", "reghdfe", "reghdfe y x, vce(cluster g h)", "the same", REGHDFE),
    ("ols_two_way_cluster", "ivreg2", "ivreg2 y x, cluster(g h)", "none", IVREG2),
]
WRITTEN_FOR = dict.fromkeys(["cluster2", "cgmreg", "reghdfe", "ivreg2"], "Stata")

# ----- method, program, what to add to the call, and the convention that it gives: None for the
# ----- one of the key, or a place in CONVENTIONS. Then, for Python, the same as arguments of the
# ----- function in `packages.py`; for what we could not run, where it says so.

KEY = None
CORRECT = 'cov_kwds={{"groups": {}, "use_correction": False}}'
OPTIONS = [
    ("cox_regression", "survival", 'ties = "breslow"', 0),
    ("cox_regression", "survival", 'ties = "exact"', 1),
    ("cox_regression", "statsmodels", 'ties="efron"', KEY, {"ties": "efron"}),
    ("cox_regression", "scikit-survival", 'ties="efron"', KEY, {"ties": "efron"}),
    ("cox_regression", "SAS", "TIES=EFRON", KEY, SAS),
    ("cox_regression", "SAS", "TIES=DISCRETE", 1, SAS),
    ("cox_regression", "SAS", "TIES=EXACT", 2, SAS),
    ("cox_regression", "Stata", "efron", KEY, STATA.format("ststcox")),
    ("cox_regression", "Stata", "exactp", 1, STATA.format("ststcox")),
    ("cox_regression", "Stata", "exactm", 2, STATA.format("ststcox")),
    ("icc_agreement", "irr", 'model = "twoway", type = "agreement"', KEY),
    ("icc_agreement", "irr", 'model = "twoway", type = "consistency"', 0),
    ("icc_agreement", "Stata", "consistency", 0, STATA.format("ricc")),
    ("icc_agreement", "Stata", "icc score subject", 1, STATA.format("ricc")),
    ("icc_agreement", "SPSS", "/ICC=MODEL(RANDOM) TYPE(ABSOLUTE)", KEY, SPSS),
    ("icc_agreement", "SPSS", "/ICC=MODEL(ONEWAY)", 1, SPSS),
    ("random_effects", "metafor", 'method = "DL"', KEY),
    ("random_effects", "metafor", 'method = "PM"', 1),
    ("random_effects", "statsmodels", 'method_re="dl"', KEY, {"method_re": "dl"}),
    ("random_effects", "Stata", "random(dlaird)", KEY, STATA.format("metametasummarize")),
    ("random_effects", "Stata", "random(ebayes)", 1, STATA.format("metametasummarize")),
    ("ols_cluster", "sandwich", 'type = "HC0", cadjust = FALSE', 0),
    ("ols_cluster", "fixest", "ssc = ssc(K.adj = FALSE, G.adj = FALSE)", 0),
    ("ols_cluster", "statsmodels", CORRECT.format("g"), 0, {"use_correction": False}),
    ("ols_cluster", "linearmodels", "debiased=True", KEY, {"debiased": True}),
    ("ols_cluster", "ivreg2", "small", KEY, IVREG2),
    ("ols_two_way_cluster", "sandwich", 'type = "HC0", cadjust = FALSE', 1),
    ("ols_two_way_cluster", "fixest", 'ssc = ssc(G.df = "conventional")', KEY),
    ("ols_two_way_cluster", "fixest", "ssc = ssc(K.adj = FALSE, G.adj = FALSE)", 1),
    ("ols_two_way_cluster", "statsmodels", CORRECT.format("g_and_h"), 1,
     {"use_correction": False}),
    ("ols_two_way_cluster", "linearmodels", "debiased=True", KEY, {"debiased": True}),
    ("ols_two_way_cluster", "pyfixest", 'ssc=ssc(G_df="conventional")', KEY,
     {"ssc": {"G_df": "conventional"}}),
    ("ols_two_way_cluster", "pyfixest", "ssc=ssc(k_adj=False, G_adj=False)", 1,
     {"ssc": {"k_adj": False, "G_adj": False}}),
    ("ols_two_way_cluster", "ivreg2", "small", 0, IVREG2),
    ("newey_west", "sandwich", "prewhite = FALSE", 0),
    ("newey_west", "sandwich", "prewhite = FALSE, adjust = TRUE", KEY),
    ("newey_west", "statsmodels", 'cov_kwds={"maxlags": 3, "use_correction": True}', KEY,
     {"use_correction": True}),
    ("newey_west", "linearmodels", "debiased=True", KEY, {"debiased": True}),
    ("mack_chain_ladder", "ChainLadder", 'est.sigma = "Mack"', KEY),
    ("mack_chain_ladder", "chainladder", 'sigma_interpolation="mack"', KEY,
     {"sigma_interpolation": "mack"}),
    ("one_year_reserve_risk", "ChainLadder", 'est.sigma = "Mack"', KEY),
    ("buhlmann_straub", "actuar", 'method = "iterative"', 1),
]


# ----- what to know before using one of those options. For random_effects, `results/packages.csv`
# ----- has the law that it breaks, and `experiment/below_zero.py` counts how often. For the
# ----- two of clustered errors, `tests/test_stata18.py` compares the numbers.

WARNINGS = {
    "kaplan_meier": "The 95% interval of the curve is a choice too. `survfit` in R works it out on "
    "the logarithm of the curve. `sts list` in Stata and `PROC LIFETEST` in SAS work it out on the "
    "logarithm of minus that logarithm. In the placebo group of the same trial, the curve at week "
    "17 is 0.0952. Its interval is 0.0255 to 0.356 in R and 0.0163 to 0.2612 in Stata, and "
    "[one page prints both](https://grodri.github.io/demography/kaplanmeier). Both are right. "
    "In R, `conf.type = \"log-log\"` gives that of Stata. Say which one you give. The curve is "
    "not in the middle of either, so before you call the interval of somebody else wrong, try "
    "both.",
    "ols_cluster": "With fixed effects there is one more choice. When each of them lies inside one "
    "group (one for each person, with the errors grouped by person or by something larger), "
    "programs differ on whether they count in K. `xtreg, fe`, `xtdidregress` and `reghdfe` in "
    "Stata, `feols` and `felm` in R and pyfixest in Python leave them out, as [Cameron and Miller]"
    "(https://doi.org/10.3368/jhr.50.2.317) recommend. `areg` and `didregress` in Stata count "
    "them, and so do `lm` in R and statsmodels when each one goes in as a dummy. The coefficient "
    "is the same. On made-up data of 500 counties over five years, Stata 18 gave an error of "
    "0.0058 with `xtdidregress` and of 0.0065 with `didregress`. With two rows for each person, "
    "the second is 1.41 times the first. To leave them out in statsmodels, multiply the error by "
    "sqrt((N - K) / (N - K + F)), where F is the number of fixed effects inside the groups, less "
    "1. statsmodels also counts a column that repeats another, and R and Stata drop it.\n\n"
    "After a logit, `vce(cluster g)` in Stata and `vcovCL` in R multiply by G / (G - 1) only, and "
    "statsmodels and `feglm` by (N - 1) / (N - K) too.",
    "ols_two_way_cluster": "With few groups in one of the groupings, the sum of the three parts can "
    "have an eigenvalue below 0. Stata sets it to 0, and so do reghdfe, cgmreg and fixest. In "
    "sandwich you add `fix = TRUE`. statsmodels, cluster2 and ivreg2 leave it. On data with eight "
    "groups in one of them, one of the errors of statsmodels is 2% smaller than that of Stata. "
    "What is left after setting it to 0 can depend on the units of the data. On data with six "
    "groups in one of them, `areg` in Stata 18 gave 0.0099 as the error of one variable, and "
    "0.00098 when the other variable was multiplied by 1,000. reghdfe divides each variable by its "
    "standard deviation first, so a change of units does not move its errors. When this happens, "
    "say so with the result.",
    "random_effects": "Careful with `method_re=\"dl\"` in statsmodels 0.12 to 0.15.0. When the "
    "studies differ less than chance alone would make them differ, the variance between studies "
    "of this method is 0, and there it comes out negative. `sd_eff_w_re` is then wrong, nine "
    "times in ten too small, or nan, and as a rule nothing warns of it. Look at `tau2`: if it is "
    "below 0, the right answer is that of the fixed effect, `mean_effect_fe` and `sd_eff_w_fe`. "
    "It was [reported and corrected]"
    "(https://github.com/statsmodels/statsmodels/issues/10520) in October 2026, and on 25 "
    "December there was still no version with the correction.",
}


def measured():
    """What each package gave when we ran it: (method, package) -> its row."""
    rows = {}
    for file, language in (("packages.csv", "Python"), ("packages_r.csv", "R")):
        with open(ROOT / "results" / file, encoding="utf-8", newline="") as lines:
            for row in csv.DictReader(lines):
                rows[row["method"], row["package"]] = {**row, "language": language}
    return rows


def name_of(method, place):
    return OWN[method] if place is None else CONVENTIONS[method][place].name


def rows():
    """Every call of DEFAULTS and of LATER, first as it is and then with each of its options."""
    out = []
    ran = measured()
    for method, program, code, answer, *source in DEFAULTS + LATER:
        known = ran.get((method, program))
        language = known["language"] if known else WRITTEN_FOR.get(program, program)
        kept = [("", LABELS[method][answer], *source)] + [
            option[2:] for option in OPTIONS if option[:2] == (method, program)
        ]
        for add, place, *rest in kept:
            where = f"We ran {program} {known['version']}." if known else rest[0]
            out.append({
                "method": method, "program": program, "language": language, "call": code,
                "add": add, "follows": name_of(method, place), "source": where,
                "place": place, "arguments": rest[0] if rest and known else {},
            })
    return out


def followed(got, gives):
    """The convention whose numbers are the nearest to what a program gave, and how near."""
    far = []
    for one in gives:
        shared = [k for k in one if k in got and np.size(one[k]) == np.size(got[k])]
        gaps = [
            np.max(np.abs(np.ravel(got[k]) - np.ravel(one[k])) / (np.abs(np.ravel(one[k])) + 1e-12))
            for k in shared if np.any(np.ravel(one[k]))
        ]
        far.append(max(gaps, default=np.inf))
    nearest = int(np.argmin(far))
    return (None if nearest == 0 else nearest - 1), far[nearest]


def run():
    from . import packages

    calls = {(method, package): function for method, package, function, *_ in packages.CALLS}
    for row in rows():
        if row["language"] != "Python":
            continue
        name = row["method"]
        for example in ENTRIES[name].examples:
            given = example.arguments()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                got = calls[name, row["program"]](*given, **row["arguments"])
            functions = [load(name), *(other.function for other in CONVENTIONS[name])]
            place, gap = followed(got, [call(function, given) for function in functions])
            if place != row["place"] or gap > 2e-3:
                raise SystemExit(f"{name}, {row['program']}, {row['add'] or 'as it is'}: on "
                                 f"{example.name} it is {name_of(name, place)}, off by {gap:.1g}")
        print(f"{name:22} {row['program']:16} {row['add'] or 'as it is':48} {row['follows']}")


def main(arguments):
    if "--run" in arguments:
        return run()
    kept = rows()
    with open(FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    print(f"{FILE.name}: {len(kept)} calls, {sum('We ran' in r['source'] for r in kept)} of them run")


if __name__ == "__main__":
    main(sys.argv[1:])
