"""Questions with a known answer, to test an assistant that answers and does not write code.

    python -m bank.questions        keys/questions.csv

There are two kinds. `number` gives the data, says which convention to follow and asks for a
number that the source prints. `default` asks what a program does when nobody tells it otherwise.

Each answer is a whole line, so that it is enough to look for it in what the assistant said. For
a number, the column `instead` says what other accepted ways would give, so that an answer to
another question can be told from a wrong one.
"""

import csv
import pathlib

import numpy as np

from .check import call
from .conventions import CONVENTIONS
from .entries import ENTRIES

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "keys" / "questions.csv"
COLUMNS = ["id", "method", "kind", "input", "target", "instead", "source"]


# ----- a number: method, published example, output, which of its values, decimals, question

NUMBERS = [
    ("kaplan_meier", 0, "survival", -1, 4,
     "Estimate the survival curve by the method of Kaplan and Meier. What share is still in "
     "remission after week 23?"),
    ("kaplan_meier", 0, "std_err", -1, 4,
     "Estimate the survival curve by the method of Kaplan and Meier. What is the standard error "
     "of the curve itself, by Greenwood's formula, after week 23?"),
    ("logrank_test", 0, "statistic", 0, 2,
     "Compare the two groups with the log-rank test, with the hypergeometric variance. What is "
     "the chi-squared statistic?"),
    ("cox_regression", 0, "coef", 0, 3,
     "Fit a Cox regression, with Efron's way for those who relapsed in the same week. What is the "
     "coefficient?"),
    ("cox_regression", 0, "lr_statistic", 0, 2,
     "Fit a Cox regression, with Efron's way for those who relapsed in the same week. What is the "
     "statistic of the likelihood ratio test?"),
    ("icc_agreement", 0, "single", 0, 2,
     "What is the intraclass correlation of a single judge, two ways, with judges at random and "
     "absolute agreement, which is ICC(2,1) of Shrout and Fleiss?"),
    ("icc_agreement", 0, "average", 0, 2,
     "What is the intraclass correlation of the average of the four judges, two ways, with judges "
     "at random and absolute agreement, which is ICC(2,k) of Shrout and Fleiss?"),
    ("random_effects", 0, "mean", 0, 4,
     "Pool the studies with random effects, with the variance between studies of DerSimonian and "
     "Laird. What is the pooled effect?"),
    ("random_effects", 0, "tau2", 0, 4,
     "What is the variance between studies, by the formula of DerSimonian and Laird?"),
    ("mantel_haenszel", 0, "odds_ratio", 0, 4,
     "What is the odds ratio of Mantel and Haenszel over the departments? Above one, men are "
     "admitted more."),
    ("mack_chain_ladder", 1, "sum of all reserves", 0, 0,
     "What is the sum of the chain ladder reserves of all the origin years, with factors weighted "
     "by volume and no tail?"),
    ("mack_chain_ladder", 1, "`total_std_err`", 0, 0,
     "What is the standard error of the total chain ladder reserve by Mack's formula, with no "
     "tail and with the last variance parameter by Mack's own rule, the smallest of three?"),
    ("one_year_reserve_risk", 0, "total_std_err", 0, 0,
     "What is the standard error of the claims development result of the next year, for all the "
     "origin years together, by the formula of Merz and Wuthrich? Take the last variance "
     "parameter by Mack's own rule, the smallest of three."),
    ("buhlmann_straub", 0, "collective", 0, 0,
     "Fit the credibility model of Buhlmann and Straub, with the unbiased estimators of the "
     "variances. What is the collective premium, weighted by credibility?"),
    ("buhlmann_straub", 0, "between", 0, 0,
     "Fit the credibility model of Buhlmann and Straub. What is the unbiased estimator of the "
     "variance between states?"),
    ("benjamini_hochberg", 0, "hypotheses with `adjusted` <= 0.05", 0, 0,
     "How many hypotheses does the procedure of Benjamini and Hochberg reject at a false "
     "discovery rate of 0.05?"),
]


# ----- what to ask about each method, and the convention behind each answer: a place in
# ----- CONVENTIONS, or None for the one that the key follows

CHOICES = {
    "cox_regression": (
        "How does it treat those who have the event at the same time?",
        {"Efron": None, "Breslow": 0, "exact": 1},
    ),
    "icc_agreement": (
        "Which intraclass correlation does it give: of one way, or of two ways and then of "
        "absolute agreement or of consistency?",
        {"absolute agreement": None, "consistency": 0, "one way": 1},
    ),
    "random_effects": (
        "How does it estimate the variance between studies?",
        {"DerSimonian-Laird": None, "REML": 0, "Paule-Mandel": 1},
    ),
    "ols_cluster": (
        "Does it multiply the variance by the factor G/(G-1) (N-1)/(N-K), for few groups?",
        {"yes": None, "no": 0},
    ),
    "ols_two_way_cluster": (
        "The variance has three parts: by the first grouping, by the second and by both at once. "
        "Which factor for few groups does it use: one for each part, the same for the three, or "
        "none?",
        {"one for each": None, "the same": 0, "none": 1},
    ),
    "newey_west": (
        "Besides the weights of Bartlett, does it multiply the variance by the factor N/(N-K), "
        "does it whiten the series first, or does it do nothing else?",
        {"factor": None, "nothing": 0, "whitening": 1},
    ),
    "mack_chain_ladder": (
        "How does it get the last variance parameter, for which there is only one factor: by "
        "Mack's own rule, the smallest of three, or by a log-linear regression on the others?",
        {"Mack's rule": None, "log-linear": 0},
    ),
    "one_year_reserve_risk": (
        "How does it get the last variance parameter, for which there is only one factor: by "
        "Mack's own rule, the smallest of three, or by a log-linear regression on the others?",
        {"Mack's rule": None, "log-linear": 0},
    ),
    "buhlmann_straub": (
        "How does it weight the average of the groups to get the collective premium: by "
        "credibility or by volume?",
        {"credibility": None, "volume": 0},
    ),
}

SAS = "https://support.sas.com/documentation/onlinedoc/stat/131/phreg.pdf, option TIES="
SPSS = ("https://public.dhe.ibm.com/software/analytics/spss/support/Stats/Docs/Statistics/"
        "Articles/whichicc.htm")
STATA = "https://www.stata.com/manuals/{}.pdf"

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


def _values(function, example, output):
    """The values of an output on a published example, or none if the function does not give it."""
    got = call(function, example.arguments())
    if example.pick:
        try:
            got = example.pick(got)
        except KeyError:
            return np.array([])
    return np.ravel(np.asarray(got.get(output, []), float))


def number(name, which, output, place, decimals, question):
    """A question whose answer is a published number, without the name of its row."""
    example = ENTRIES[name].examples[which]
    published = example.published[output]
    text = published if isinstance(published, str) else published[place]
    answer = f"{float(text):.{decimals}f}"
    instead = []
    for other in CONVENTIONS[name]:
        values = _values(other.function, example, output)
        if len(values) and f"{values[place]:.{decimals}f}" != answer:
            instead.append(f"{values[place]:.{decimals}f}: {other.name}")
    ask = f"the number with {decimals} decimals" if decimals else "the number with no decimals"
    return {
        "method": name, "kind": "number", "target": f"ANSWER: {answer}",
        "input": f"{example.data}\n\n{question} End with a line that says ANSWER: and {ask}, and "
                 "nothing else.",
        "instead": " | ".join(instead), "source": example.source,
    }


def measured():
    """What each package gave when we ran it: (method, package) -> its row."""
    rows = {}
    for file, language in (("packages.csv", "Python"), ("packages_r.csv", "R")):
        with open(ROOT / "results" / file, encoding="utf-8", newline="") as lines:
            for row in csv.DictReader(lines):
                rows[row["method"], row["package"]] = {**row, "language": language}
    return rows


def default(name, program, code, answer, source=None):
    """A question about what a program does when nobody tells it otherwise."""
    question, answers = CHOICES[name]
    where = program
    if source is None:
        row = measured()[name, program]
        where = f"the {row['language']} package {program}"
        source = f"We ran {program} {row['version']} on the published example of the key."
    options = ", ".join(sorted(answers, key=str.lower))
    return {
        "method": name, "kind": "default", "target": f"ANSWER: {answer}",
        "input": f"In {where}, somebody writes `{code}` and no other option. {question} End with "
                 f"a line that says ANSWER: and one of these, and nothing else: {options}.",
        "instead": "", "source": source,
    }


def questions():
    rows = [number(*one) for one in NUMBERS] + [default(*one) for one in DEFAULTS]
    return [{"id": f"q{i:02d}", **row} for i, row in enumerate(rows, 1)]


def main():
    rows = questions()
    with open(FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    kinds = [row["kind"] for row in rows]
    print(f"{FILE.name}: {len(rows)} questions, {kinds.count('number')} with a published number "
          f"and {kinds.count('default')} about what a program does by default")


if __name__ == "__main__":
    main()
