"""Writes what the page in docs/ shows: nine questions, with all their right answers.

    python -m bank.page          docs/keys.js
    python -m bank.page --run    runs the R and the Python that the page gives away, and checks
                                 that they give the numbers written next to them

The numbers are those of the bank and of `results/`. What is written here is how to ask each
question, how to name each answer and why they part.
"""

import collections
import contextlib
import csv
import dataclasses
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import numpy as np

from .check import call, load
from .conventions import CONVENTIONS
from .data import STUDY_VARIANCE
from .entries import ENTRIES
from .options import rows

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "docs" / "keys.js"
RESULTS = ROOT / "results"


@dataclasses.dataclass
class Answer:
    """One convention, in the words of the page."""

    name: str
    right: str                    # "Right, if R is grading"


@dataclasses.dataclass
class Question:
    ask: str
    output: str                   # which of `outputs` answers it
    decimals: int
    answers: list                 # that of the key, and then those of CONVENTIONS, in its order
    why: str                      # why they part
    outputs: dict                 # what somebody may have in hand -> how to get it
    source: tuple                 # who printed the data and one of the answers
    write: dict = dataclasses.field(default_factory=dict)    # what `options.py` does not say
    r: str = ""
    python: str = ""
    example: int = 0              # which of the published ones


# ----- the data, written as each language reads them

WEEKS = "6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35"
OTHERS = "1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23"
RELAPSE = "1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0"
EFFECT = "0.09452437, 0.27735640, 0.36654635, 0.66438510, 0.46180798, 0.18516464"
VARIANCE = "0.03294729, 0.03070488, 0.04987975, 0.01051408, 0.04266460, 0.02342033"

TRIAL_R = f"""library(survival)

weeks   <- c({WEEKS},
             {OTHERS})
relapse <- c({RELAPSE}, rep(1, 21))
drug    <- rep(c(1, 0), each = 21)
"""

TRIAL_PYTHON = f"""weeks = np.array([{WEEKS},
                  {OTHERS}])
relapse = np.array([{RELAPSE}] + [1] * 21)
drug = np.array([1] * 21 + [0] * 21)
"""


def of(output, i=0):
    return lambda got: np.ravel(got[output])[i]


def each(output, name, places, start=0):
    """An output with a value for each place: how to call it there -> how to get it."""
    return {name.format(place): of(output, start + i) for i, place in enumerate(places)}


def i2_of_metafor(got):
    """What part of the spread is between studies, from the estimate of that variance."""
    weight = 1 / np.array(STUDY_VARIANCE)
    within = (len(weight) - 1) * weight.sum() / (weight.sum() ** 2 - np.sum(weight**2))
    return 100 * got["tau2"] / (got["tau2"] + within)


def end(side, center="mean"):
    return lambda got: np.ravel(got[center])[0] + side * 1.959964 * np.ravel(got["std_err"])[0]


ORDER = ["second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth"]
LAST = "The last variance {}."

QUESTIONS = {
    "cox_regression": Question(
        ask="In 1972, David Cox presented his regression with 42 patients who had leukemia. Half "
            "of them took the drug 6-MP, and several relapsed in the same week. What is the "
            "coefficient of the drug?",
        output="the coefficient", decimals=3,
        answers=[
            Answer("Efron’s way with ties.", "if R or lifelines is grading"),
            Answer("Breslow’s way with ties.",
                   "if Stata, SAS, statsmodels or scikit-survival is grading"),
            Answer("Cox’s own way with ties.", "if you ask R, Stata or SAS for it"),
            Answer("Every order of those who are tied counts.", "if you ask Stata or SAS for it"),
        ],
        why="Patients who relapse in the same week are tied, and the method needs to know who went "
            "first. Nobody does, so each way fills the gap with a rule of its own. With no ties, "
            "the four answers are the same.",
        outputs={
            "the coefficient": of("coef"),
            "the coefficient, with the placebo as 1 and the drug as 0": lambda g: -g["coef"][0],
            "the standard error of the coefficient": of("std_err"),
            "the hazard ratio of the drug": lambda g: np.exp(g["coef"][0]),
            "the hazard ratio of the placebo": lambda g: np.exp(-g["coef"][0]),
            "the low end of the hazard ratio of the drug, at 95%":
                lambda g: np.exp(end(-1, "coef")(g)),
            "the high end of the hazard ratio of the drug, at 95%":
                lambda g: np.exp(end(1, "coef")(g)),
            "the z of the drug": lambda g: g["coef"][0] / g["std_err"][0],
            "the likelihood ratio statistic": of("lr_statistic"),
        },
        source=("G. Rodríguez", "https://grodri.github.io/survival/cox"),
        r=TRIAL_R + """
coef(coxph(Surv(weeks, relapse) ~ drug))                      # -1.572125
coef(coxph(Surv(weeks, relapse) ~ drug, ties = "breslow"))    # -1.509191
coef(coxph(Surv(weeks, relapse) ~ drug, ties = "exact"))      # -1.628244
""",
        python="import numpy as np\nfrom statsmodels.api import PHReg\n\n" + TRIAL_PYTHON + """
print(PHReg(weeks, drug, status=relapse).fit().params)                  # -1.509191
print(PHReg(weeks, drug, status=relapse, ties="efron").fit().params)    # -1.572125
""",
    ),
    "icc_agreement": Question(
        ask="Four judges score the same six subjects (Shrout and Fleiss, 1979). How far do they "
            "agree? Give the intraclass correlation of a single score.",
        output="the agreement of a single score", decimals=3,
        answers=[
            Answer("Two ways and absolute agreement, ICC(2,1).", "if Stata is grading"),
            Answer("Consistency, ICC(3,1). It forgives a judge who always scores higher.",
                   "if SPSS is grading"),
            Answer("One way, ICC(1,1). Each subject would have other judges.",
                   "if the R package irr is grading"),
        ],
        why="One of the four scores much lower than the rest. Is that disagreement? And are these "
            "the only judges that matter, or a sample of all of them? Each form answers those two "
            "questions in its own way.",
        outputs={
            "the agreement of a single score": of("single"),
            "the agreement of the average of the four judges": of("average"),
        },
        source=("D. Howell", "https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html"),
        r="""scores <- rbind(c(9, 2, 5, 8), c(6, 1, 3, 2), c(8, 4, 6, 8),
                c(7, 1, 2, 6), c(10, 5, 6, 9), c(6, 2, 4, 7))

irr::icc(scores)$value                                            # 0.1657418
irr::icc(scores, model = "twoway", type = "agreement")$value      # 0.2897638
irr::icc(scores, model = "twoway", type = "consistency")$value    # 0.7148407
""",
    ),
    "random_effects": Question(
        ask="A textbook pools six studies, made up for the purpose, with random effects "
            "(Borenstein and others, 2009). What is the average effect?",
        output="the average effect", decimals=3,
        answers=[
            Answer("The variance between studies of DerSimonian and Laird.",
                   "if the textbook is grading"),
            Answer("The variance between studies by restricted maximum likelihood.",
                   "if metafor or Stata is grading"),
            Answer("The variance between studies of Paule and Mandel.",
                   "if statsmodels is grading"),
        ],
        why="The weight of each study depends on how far apart the true effects are, and there are "
            "several ways to estimate that.",
        outputs={
            "the average effect": of("mean"),
            "the standard error of the average effect": of("std_err"),
            "the low end of the 95% interval": end(-1),
            "the high end of the 95% interval": end(1),
            "the variance between studies": of("tau2"),
            "the standard deviation between studies": lambda g: np.sqrt(g["tau2"]),
            "Q": of("q"),
            "I², from Q": of("i2"),
            "I², as metafor works it out": i2_of_metafor,
        },
        source=("W. Viechtbauer",
                "https://wviechtb.github.io/meta_analysis_books/borenstein2009.html"),
        r=f"""library(metafor)

effect   <- c({EFFECT})
variance <- c({VARIANCE})

coef(rma(effect, variance))                   # 0.3604
coef(rma(effect, variance, method = "DL"))    # 0.3582
coef(rma(effect, variance, method = "PM"))    # 0.3660
""",
        python=f"""import numpy as np
from statsmodels.stats.meta_analysis import combine_effects

effect = np.array([{EFFECT}])
variance = np.array([{VARIANCE}])

print(combine_effects(effect, variance).mean_effect_re)                    # 0.3660
print(combine_effects(effect, variance, method_re="dl").mean_effect_re)    # 0.3582
""",
    ),
    "kaplan_meier": Question(
        ask="At week 6, 85.7% of the 21 patients who took 6-MP are still in remission, by Kaplan "
            "and Meier. What is the standard error of that share?",
        output="the standard error in week 6", decimals=3,
        answers=[
            Answer("The error of the curve, by Greenwood’s formula.",
                   "if Stata, statsmodels or summary() in R is grading"),
            Answer("The error of the logarithm of the curve.", "if survfit() in R is grading"),
        ],
        why="R keeps the error of the logarithm in the column std.err of survfit(), and gives the "
            "error of the curve in the column std.err of its summary(). It is the same name for "
            "two numbers.",
        outputs={
            **each("survival", "the curve in week {}", (6, 7, 10, 13, 16, 22, 23)),
            **each("std_err", "the standard error in week {}", (6, 7, 10, 13, 16, 22, 23)),
        },
        source=("G. Rodríguez", "https://grodri.github.io/demography/kaplanmeier"),
        write={
            0: [("R, survival", "summary(survfit(Surv(time, event) ~ 1))$std.err"),
                ("Python, statsmodels", "SurvfuncRight(time, event).surv_prob_se"),
                ("Stata", "sts list")],
            1: [("R, survival", "survfit(Surv(time, event) ~ 1)$std.err")],
        },
        r=f"""library(survival)

weeks   <- c({WEEKS})
relapse <- c({RELAPSE})
curve   <- survfit(Surv(weeks, relapse) ~ 1)

curve$std.err[1]             # 0.08908708
summary(curve)$std.err[1]    # 0.07636035
""",
        python=f"""import numpy as np
from statsmodels.api import SurvfuncRight

weeks = np.array([{WEEKS}])
relapse = np.array([{RELAPSE}])

print(SurvfuncRight(weeks, relapse).surv_prob_se[0])    # 0.07636035
""",
    ),
    "logrank_test": Question(
        ask="The drug against the placebo, with the same 42 patients. What is the log-rank "
            "statistic?",
        output="the statistic", decimals=2,
        answers=[
            Answer("With the exact variance, the hypergeometric one.",
                   "if a program is grading"),
            Answer("The short form, for a day without a computer.", "if you work it out by hand"),
        ],
        why="The short form adds (observed − expected)² / expected over the two groups. The other "
            "divides by the exact variance, and comes out larger.",
        outputs={
            "the relapses expected with the drug": of("expected"),
            "the relapses expected with the placebo": lambda g: 30 - np.ravel(g["expected"])[0],
            "the statistic": of("statistic"),
            "the p-value": of("p_value"),
        },
        source=("T. O’Brien",
                "https://webpages.math.luc.edu/~tobrien/courses/newab/SurviveHO1.pdf"),
        write={
            0: [("R, survival", "survdiff(Surv(time, event) ~ group)"),
                ("Python, statsmodels", "survdiff(time, event, group)"),
                ("Python, lifelines", "multivariate_logrank_test(time, group, event)"),
                ("Python, scikit-survival", "compare_survival(y, group)"),
                ("SAS", "PROC LIFETEST; TIME time*event(0); STRATA group;")],
            1: [("R, survival", "the two numbers under (O-E)^2/E in survdiff(), added")],
        },
        r=TRIAL_R + """test    <- survdiff(Surv(weeks, relapse) ~ drug)

test$chisq                                 # 16.79294
sum((test$obs - test$exp)^2 / test$exp)    # 15.23285
""",
        python="import numpy as np\nfrom statsmodels.duration.survfunc import survdiff\n\n"
        + TRIAL_PYTHON + """
statistic, p_value = survdiff(weeks, relapse, drug)
print(statistic)    # 16.79294
""",
    ),
    "mantel_haenszel": Question(
        ask="The six largest graduate departments of Berkeley, in 1973. Department by department, "
            "what is the odds ratio of admission between men and women (Mantel and Haenszel)?",
        output="the odds ratio", decimals=3,
        answers=[
            Answer("The odds of the men over those of the women.",
                   "if the question is about the men"),
            Answer("The odds of the women over those of the men.",
                   "if the question is about the women"),
        ],
        why="It is one result, read from each side: 1 / 0.905 is 1.105. Which one a program gives "
            "depends on the order of the rows and the columns, and its output seldom says who is "
            "compared with whom.",
        outputs={
            "the odds ratio": of("odds_ratio"),
            "the logarithm of the odds ratio": lambda g: np.log(g["odds_ratio"]),
            "the low end of the 95% interval": of("ci_low"),
            "the high end of the 95% interval": of("ci_high"),
        },
        source=("the help of R",
                "https://www.datanovia.com/learn/biostatistics/categorical/"
                "cochran-mantel-haenszel-test-in-r"),
        write={
            0: [("R", "mantelhaen.test(UCBAdmissions)"),
                ("Python, statsmodels", "StratifiedTable(tables).oddsratio_pooled")],
            1: [("R", "mantelhaen.test(UCBAdmissions[, 2:1, ])"),
                ("Python, statsmodels",
                 "StratifiedTable([t[:, ::-1] for t in tables]).oddsratio_pooled")],
        },
        r="""# R brings the data: UCBAdmissions
mantelhaen.test(UCBAdmissions)$estimate             # 0.9046968
mantelhaen.test(UCBAdmissions[, 2:1, ])$estimate    # 1.105343
""",
        python="""import numpy as np
from statsmodels.stats.contingency_tables import StratifiedTable

# one table per department: the first row is admitted, and the first column is men
tables = [np.array(table, float) for table in (
    [[512, 89], [313, 19]], [[353, 17], [207, 8]], [[120, 202], [205, 391]],
    [[138, 131], [279, 244]], [[53, 94], [138, 299]], [[22, 24], [351, 317]],
)]

print(StratifiedTable(tables).oddsratio_pooled)                           # 0.9046968
print(StratifiedTable([t[:, ::-1] for t in tables]).oddsratio_pooled)     # 1.105343
""",
    ),
    "mack_chain_ladder": Question(
        ask="Claims of the Reinsurance Association of America. By chain ladder, the reserve of "
            "1982 is 154. What is its standard error, by Mack’s method?",
        output="the standard error of the reserve of 1982", decimals=0,
        answers=[
            Answer(LAST.format("by Mack’s own rule"), "if Mack is grading"),
            Answer(LAST.format("from a straight line through the logarithms of the others"),
                   "if ChainLadder in R or chainladder in Python is grading"),
        ],
        why="The last step of the triangle has been seen only once, and a variance needs two. Mack "
            "wrote a rule for that gap. The packages extend a straight line through the logarithms "
            "of the other steps.",
        outputs={
            **each("reserve", "the reserve of {}", range(1982, 1991), 1),
            "the whole reserve": lambda g: np.sum(g["reserve"]),
            **each("std_err", "the standard error of the reserve of {}", range(1982, 1991), 1),
            "the standard error of the whole reserve": of("total_std_err"),
        },
        source=("the guide of ChainLadder",
                "https://cran.r-project.org/web/packages/ChainLadder/vignettes/ChainLadder.html"),
        example=1,
        r="""library(ChainLadder)    # it brings the data: RAA

summary(MackChainLadder(RAA))$ByOrigin$Mack.S.E[2]                        # 142.9317
summary(MackChainLadder(RAA, est.sigma = "Mack"))$ByOrigin$Mack.S.E[2]    # 206.2201
""",
        python="""import chainladder as cl

raa = cl.load_sample("raa")

for rule in ("log-linear", "mack"):    # 142.9317, 206.2201
    steps = cl.Development(sigma_interpolation=rule).fit_transform(raa)
    print(cl.MackChainladder().fit(steps).summary_.to_frame()["Mack Std Err"].iloc[1])
""",
    ),
    "one_year_reserve_risk": Question(
        ask="The triangle of Merz and Wüthrich (2008). By chain ladder, the reserve of the second "
            "year is 4,378. How far can it move in one year? Give its standard error.",
        output="the one-year error of the second year", decimals=0,
        answers=[
            Answer(LAST.format("by Mack’s own rule"), "if Merz and Wüthrich are grading"),
            Answer(LAST.format("from a straight line through the logarithms of the others"),
                   "if ChainLadder in R is grading"),
        ],
        why="It is the gap of the question before: the last step of the triangle has been seen "
            "only once. Here, one way of filling it gives almost three times the other.",
        outputs={
            **each("reserve", "the reserve of the {} year", ORDER, 1),
            "the whole reserve": lambda g: np.sum(g["reserve"]),
            **each("std_err", "the one-year error of the {} year", ORDER, 1),
            "the one-year error of the whole reserve": of("total_std_err"),
        },
        source=("M. Merz and M. V. Wüthrich",
                "https://www.casact.org/pubs/forum/08fforum/21merz_wuetrich.pdf"),
        r="""library(ChainLadder)    # it brings the data: MW2008

CDR(MackChainLadder(MW2008))[2, "CDR(1)S.E."]                        # 1577.582
CDR(MackChainLadder(MW2008, est.sigma = "Mack"))[2, "CDR(1)S.E."]    # 566.1744
""",
    ),
    "buhlmann_straub": Question(
        ask="Bodily injury claims in five states, over twelve quarters (Hachemeister, 1975). What "
            "is the collective premium of Bühlmann and Straub?",
        output="the collective premium", decimals=0,
        answers=[
            Answer("The average weighted by credibility, with unbiased variances.",
                   "if the R package actuar is grading"),
            Answer("The average weighted by volume.",
                   "if the textbook Loss Data Analytics is grading"),
            Answer("The variance between states by iteration, as Bichsel and Straub did.",
                   "if you ask actuar for it"),
        ],
        why="An average of five states needs weights: the volume of each one, or how far its "
            "experience can be trusted. And that trust depends on the variance between states, "
            "which can be worked out once, or again and again until it settles.",
        outputs={
            "the collective premium": of("collective"),
            "the variance between states": of("between"),
            "the variance within states": of("within"),
            **each("credibility", "the credibility of state {}", range(1, 6)),
            **each("premium", "the premium of state {}", range(1, 6)),
        },
        source=("V. Goulet",
                "https://cran.r-project.org/web/packages/actuar/vignettes/credibility.pdf"),
        write={1: [("By hand", "sum(claims * volume) / sum(volume)")]},
        r="""library(actuar)    # it brings the data: hachemeister

once <- cm(~state, hachemeister,
           ratios = ratio.1:ratio.12, weights = weight.1:weight.12)
more <- cm(~state, hachemeister, method = "iterative",
           ratios = ratio.1:ratio.12, weights = weight.1:weight.12)
claims <- hachemeister[, 2:13]
volume <- hachemeister[, 14:25]

once$means[[1]]                       # 1683.713
more$means[[1]]                       # 1688.895
sum(claims * volume) / sum(volume)    # 1865.404
""",
    ),
}

NAMES = {
    "cox_regression": "Cox regression",
    "icc_agreement": "Intraclass correlation",
    "random_effects": "Random effects",
    "kaplan_meier": "Kaplan-Meier",
    "logrank_test": "Log-rank test",
    "mantel_haenszel": "Mantel-Haenszel",
    "mack_chain_ladder": "Mack chain ladder",
    "one_year_reserve_risk": "One-year reserve risk",
    "buhlmann_straub": "Bühlmann-Straub",
    "stratified_mean": "Stratified mean",
    "cluster_mean": "Cluster mean",
    "poststratified_mean": "Post-stratified mean",
    "ols_cluster": "Clustered errors",
    "ols_two_way_cluster": "Two-way clustered errors",
    "newey_west": "Newey-West errors",
    "benjamini_hochberg": "Benjamini-Hochberg",
}

# ----- where each program takes what is added to its call

PLACES = {
    ("cox_regression", "survival"): "coxph(Surv(time, event) ~ x@)",
    ("cox_regression", "lifelines"): 'CoxPHFitter().fit(table, "time", "event")@',
    ("cox_regression", "statsmodels"): "PHReg(time, x, status=event@).fit()",
    ("cox_regression", "scikit-survival"): "CoxPHSurvivalAnalysis(@).fit(X, y)",
    ("cox_regression", "SAS"): "PROC PHREG; MODEL time*event(0) = x@;",
    ("cox_regression", "Stata"): "stcox x@",
    ("icc_agreement", "irr"): "icc(ratings@)",
    ("icc_agreement", "Stata"): "icc score subject judge@",
    ("icc_agreement", "SPSS"): "RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC@.",
    ("random_effects", "metafor"): "rma(yi, vi@)",
    ("random_effects", "statsmodels"): "combine_effects(effect, variance@)",
    ("random_effects", "Stata"): "meta summarize@",
    ("mack_chain_ladder", "ChainLadder"): "MackChainLadder(triangle@)",
    ("mack_chain_ladder", "chainladder"):
        "MackChainladder().fit(Development(@).fit_transform(triangle))",
    ("one_year_reserve_risk", "ChainLadder"): "CDR(MackChainLadder(triangle@))",
    ("buhlmann_straub", "actuar"):
        "cm(~group, data, ratios = r1:r12, weights = w1:w12@)",
    ("ols_cluster", "sandwich"): "vcovCL(fit, cluster = g@)",
    ("ols_cluster", "fixest"): "feols(y ~ x, data, cluster = ~g@)",
    ("ols_cluster", "statsmodels"):
        'OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g@})',
    ("ols_cluster", "linearmodels"):
        'IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g@)',
    ("ols_cluster", "Stata"): "regress y x, vce(cluster g)@",
    ("ols_cluster", "reghdfe"): "reghdfe y x, vce(cluster g)@",
    ("ols_cluster", "ivreg2"): "ivreg2 y x, cluster(g)@",
    ("ols_two_way_cluster", "sandwich"): "vcovCL(fit, cluster = data.frame(g, h)@)",
    ("ols_two_way_cluster", "fixest"): "feols(y ~ x, data, cluster = ~g + h@)",
    ("ols_two_way_cluster", "statsmodels"):
        'OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g_and_h@})',
    ("ols_two_way_cluster", "linearmodels"):
        'IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g_and_h@)',
    ("ols_two_way_cluster", "pyfixest"): 'feols("y ~ x", data, vcov={"CRV1": "g + h"}@)',
    ("ols_two_way_cluster", "Stata"): "regress y x, vce(cluster g h)@",
    ("ols_two_way_cluster", "cluster2"): "cluster2 y x, fcluster(g) tcluster(h)@",
    ("ols_two_way_cluster", "cgmreg"): "cgmreg y x, cluster(g h)@",
    ("ols_two_way_cluster", "reghdfe"): "reghdfe y x, vce(cluster g h)@",
    ("ols_two_way_cluster", "ivreg2"): "ivreg2 y x, cluster(g h)@",
    ("newey_west", "sandwich"): "NeweyWest(fit, lag = 3@)",
    ("newey_west", "statsmodels"):
        'OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 3@})',
    ("newey_west", "linearmodels"):
        'IV2SLS(y, X, None, None).fit(cov_type="kernel", bandwidth=3@)',
    ("newey_west", "Stata"): "newey y x, lag(3)@",
}


def written(row):
    """The call of a row of `options.py`, in three parts: what is added goes in the middle."""
    before, after = PLACES[row["method"], row["program"]].split("@")
    if before + after != row["call"]:
        raise ValueError(f"{row['call']} is not the call of {row['program']}")
    add = row["add"]
    if not add:
        return [row["call"], "", ""]
    if row["language"] == "Stata" and add.startswith(row["call"].split()[0]):
        return [add, "", ""]                       # it is another call, and not an option
    if row["language"] == "Stata" and "," in before:
        return [before, f" {add}", after]          # one comma is enough for all the options
    if row["language"] == "SPSS":
        return [before, add.removeprefix("/ICC"), after]
    if row["language"] == "SAS":
        return [before, f" / {add}", after]
    if add.startswith("cov_kwds="):                # the same dictionary, with one more thing
        return [before, add.removeprefix(before[before.rindex("cov_kwds="):]).rstrip("}"), after]
    return [before, add if before.endswith("(") else f", {add}", after]


def program(row):
    return row["program"] if row["language"] == row["program"] else (
        f"{row['language']}, {row['program']}"
    )


def write_it(method, place, question):
    """What to write in each program to get the numbers of a convention."""
    others = question.write.get(0 if place is None else place + 1, [])
    return [
        {"program": program(row), "parts": written(row)}
        for row in rows() if row["method"] == method and row["place"] == place
    ] + [{"program": name, "parts": [code, "", ""]} for name, code in others]


def number(value, decimals):
    return f"{value:,.{decimals}f}".replace("-", "−")


def one_question(method, question):
    example = ENTRIES[method].examples[question.example]
    arguments = example.arguments()
    ours = call(load(method), arguments)
    given = [ours] + [
        {**ours, **call(other.function, arguments)}
        for other in CONVENTIONS[method] if not other.apart
    ]
    answer = question.outputs[question.output]
    order = sorted(range(len(given)), key=lambda i: answer(given[i]))
    if not any(question.source[1] in other.source for other in ENTRIES[method].examples):
        raise ValueError(f"{method}: {question.source[1]} is not where its example comes from")
    return {
        "id": method,
        "name": NAMES[method],
        "ask": question.ask,
        "why": question.why,
        "source": question.source,
        "output": question.output,
        "answers": [
            {
                "text": number(answer(given[i]), question.decimals),
                "name": question.answers[i].name,
                "right": question.answers[i].right,
                "write": write_it(method, None if i == 0 else i - 1, question),
            }
            for i in order
        ],
        "outputs": [
            {"name": name, "gives": [float(f"{get(given[i]):.8g}") for i in order]}
            for name, get in question.outputs.items()
        ],
        "r": question.r.strip(),
        "python": question.python.strip(),
    }


def read(name):
    with open(RESULTS / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def study():
    """What the two assistants did, one mark per function: 1 is right, 0 is not, and 2 is not
    either, but it passed its own tests and was handed in as right."""
    marks = collections.defaultdict(lambda: collections.defaultdict(list))
    for row in read("write.csv"):
        if row["assistant"] != "qwen":
            mark = 1 if row["right"] == "1" else 2 if row["silent"] == "1" else 0
            marks[row["method"]][row["condition"]].append(mark)
    told = collections.Counter()
    for row in read("telling.csv"):
        told[row["assistant"], row["condition"]] += int(row["told"])
    return {
        "written": [
            {"name": NAMES[method], **{k: sorted(v, key=[1, 0, 2].index) for k, v in one.items()}}
            for method, one in sorted(marks.items(), key=lambda m: -sum(
                mark == 1 for kind in m[1].values() for mark in kind))
        ],
        "told": {f"{assistant} {condition}": n for (assistant, condition), n in told.items()},
    }


def content():
    return {"questions": [one_question(*pair) for pair in QUESTIONS.items()], "study": study()}


# ----- the R and the Python that the page gives away


def expected(code):
    """The numbers in the comments of a snippet."""
    return [
        text for line in code.splitlines() if "#" in line
        for text in re.findall(r"-?\d+\.\d+", line.split("#", 1)[1])
    ]


def gives(output, text):
    size = len(text.split(".")[1])
    return any(
        abs(float(found) - float(text)) <= 0.6 * 10.0**-size
        for found in re.findall(r"-?\d+\.\d+(?:e-?\d+)?", output)
    )


def run(questions):
    rscript = shutil.which("Rscript") or os.environ.get("RSCRIPT")
    for method, question in questions.items():
        for language, code in (("Python", question.python), ("R", question.r)):
            if not code:
                continue
            if language == "Python":
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    exec(compile(code, method, "exec"), {})
                output = out.getvalue()
            elif rscript:
                done = subprocess.run(
                    [rscript, "-"], input="options(digits = 10)\n" + code, capture_output=True,
                    text=True, encoding="utf-8",
                    env={**os.environ, "R_LIBS": str(ROOT / ".rlib")},    # r/requirements.R
                )
                if done.returncode:
                    raise SystemExit(f"{method}, R: {done.stderr}")
                output = done.stdout
            else:
                print(f"{method}: there is no Rscript here")
                continue
            missing = [text for text in expected(code) if not gives(output, text)]
            if missing:
                raise SystemExit(f"{method}, {language}: it does not give {missing}:\n{output}")
            print(f"{method:24} {language:8} {', '.join(expected(code))}")


def main(arguments):
    if "--run" in arguments:
        return run(QUESTIONS)
    known = content()
    text = json.dumps(known, indent=1, ensure_ascii=False)
    FILE.write_text(f"const KEYS = {text};\n", encoding="utf-8", newline="\n")
    print(f"{FILE.name}: {len(known['questions'])} questions, "
          f"{sum(len(q['answers']) for q in known['questions'])} right answers")


if __name__ == "__main__":
    main(sys.argv[1:])
