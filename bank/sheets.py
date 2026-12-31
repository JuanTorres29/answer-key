"""Writes a page for each question, with all its answers marked: docs/<name>/index.html.

    python -m bank.sheets          the pages, their list in docs/index.html and docs/sitemap.xml
    python -m bank.sheets --run    runs the R and the Python of the three questions that are only
                                   here (`python -m bank.page --run` runs those of the exam)

The exam needs JavaScript and shows one answer at a time. These pages are for whoever arrives with
two numbers that do not agree and wants to know why. The answers, and what to write in each program
to get them, come from the bank. What is written here is which one to use, how to say it in a paper
and what else moves the number.
"""

import dataclasses
import html
import json
import re
import sys

from .options import STATA_18, rows
from .page import QUESTIONS, ROOT, Answer, Question, each, end, of, one_question, run
from .render import listed

DOCS = ROOT / "docs"
SITE = "https://juantorres29.github.io/answer-key/"
CODE = "https://github.com/JuanTorres29/answer-key"
INDEXNOW = "6f0d2b7c4e9148a3b5d17c60e2f39a84"    # with it, Bing and others hear of a new page
LETTERS = "ABCD"

# ----- three questions that are not in the exam, because their data do not fit in it

PETERSEN = "https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data"
IDLE = "https://www.stata-press.com/data/r18/idle2.dta"

READ_PETERSEN = f"""import pandas as pd
import statsmodels.api as sm

rows = pd.read_csv("{PETERSEN}.txt",
                   sep=r"\\s+", names=["firm", "year", "x", "y"])
model = sm.OLS(rows.y, sm.add_constant(rows.x))
"""

MORE = {
    "ols_cluster": Question(
        ask="Petersen’s test data: 5,000 rows, from 500 firms over ten years. Regress y on x and "
            "cluster the errors by year. What is the standard error of x?",
        output="the standard error of x", decimals=4, example=1,
        answers=[
            Answer("With the factor for few groups, G / (G − 1) × (N − 1) / (N − K).",
                   "if Stata, statsmodels, sandwich or fixest is grading"),
            Answer("Without the factor.", "if linearmodels or ivreg2 is grading"),
        ],
        why="The formula adds up the errors of each group, and it is exact only with a great many "
            "groups. With few it comes out too small. The factor makes up for a part of that, and "
            "here there are ten years.",
        outputs={"the standard error of x": of("std_err", 1),
                 "the standard error of the constant": of("std_err")},
        source=("M. Petersen", f"{PETERSEN}.htm"),
        r="""library(sandwich)
data("PetersenCL")    # the package brings the data

fit <- lm(y ~ x, PetersenCL)

sqrt(vcovCL(fit, cluster = ~year)[2, 2])                                   # 0.03338891
sqrt(vcovCL(fit, cluster = ~year, type = "HC0", cadjust = FALSE)[2, 2])    # 0.03167234
""",
        python=READ_PETERSEN + """
by_year = {"groups": rows.year}
print(model.fit(cov_type="cluster", cov_kwds=by_year).bse["x"])    # 0.03338891

by_year = {"groups": rows.year, "use_correction": False}
print(model.fit(cov_type="cluster", cov_kwds=by_year).bse["x"])    # 0.03167234
""",
    ),
    "ols_two_way_cluster": Question(
        ask="Petersen’s test data: 5,000 rows, from 500 firms over ten years. Regress y on x "
            "and cluster the errors by firm and by year at once. What is the standard error of x?",
        output="the standard error of x", decimals=4,
        answers=[
            Answer("Each part with its own factor for few groups.",
                   "if Stata, statsmodels or sandwich is grading"),
            Answer("One factor for the three parts, that of the grouping with fewer groups.",
                   "if reghdfe, fixest or pyfixest is grading"),
            Answer("Without any factor.", "if linearmodels or ivreg2 is grading"),
        ],
        why="The variance is a sum of three parts: by firm, plus by year, minus by both at once. "
            "Each part has a number of groups of its own, 500, 10 and 5,000, so there are several "
            "ways to correct for having few.",
        outputs={"the standard error of x": of("std_err", 1),
                 "the standard error of the constant": of("std_err")},
        source=("M. Petersen", f"{PETERSEN}.htm"),
        r="""library(fixest)
data("PetersenCL", package = "sandwich")

both <- ~firm + year
as_it_is <- feols(y ~ x, PetersenCL, cluster = both)
own      <- feols(y ~ x, PetersenCL, cluster = both, ssc = ssc(G.df = "conventional"))
none     <- feols(y ~ x, PetersenCL, cluster = both, ssc = ssc(K.adj = FALSE, G.adj = FALSE))

se(as_it_is)["x"]    # 0.05529739
se(own)["x"]         # 0.05355802
se(none)["x"]        # 0.05245446
""",
        python=READ_PETERSEN + """
both = {"groups": rows[["firm", "year"]].to_numpy()}
print(model.fit(cov_type="cluster", cov_kwds=both).bse["x"])    # 0.05355802
""",
    ),
    "newey_west": Question(
        ask="Stata’s manual has 30 readings of a computer. Regress the time that its users took on "
            "the time that it was idle, with the errors of Newey and West and 3 lags. What is the "
            "standard error of idle?",
        output="the standard error of idle", decimals=4,
        answers=[
            Answer("With the factor N / (N − K).", "if Stata is grading"),
            Answer("Without the factor.", "if statsmodels or linearmodels is grading"),
            Answer("What each period inherits from the one before is taken out first, and there is "
                   "no factor.", "if NeweyWest() in R is grading"),
        ],
        why="Stata multiplies the variance by a factor for short series, and the two packages of "
            "Python do not. The one of R does something else before it starts: it takes out what "
            "each period inherits from the one before, and puts it back at the end. That is called "
            "prewhitening.",
        outputs={"the standard error of idle": of("std_err", 1),
                 "the standard error of the constant": of("std_err")},
        source=("the manual of Stata", "https://www.stata.com/manuals/tsnewey.pdf"),
        r=f"""library(sandwich)

usage <- haven::read_dta("{IDLE}")
fit   <- lm(usr ~ idle, usage[order(usage$time), ])

sqrt(NeweyWest(fit, lag = 3)[2, 2])                                     # 0.07465578
sqrt(NeweyWest(fit, lag = 3, prewhite = FALSE)[2, 2])                   # 0.06674994
sqrt(NeweyWest(fit, lag = 3, prewhite = FALSE, adjust = TRUE)[2, 2])    # 0.06909275
""",
        python=f"""import pandas as pd
import statsmodels.api as sm

usage = pd.read_stata("{IDLE}",
                      storage_options={{"User-Agent": "pandas"}}).sort_values("time")
model = sm.OLS(usage.usr, sm.add_constant(usage.idle))

for factor in (False, True):    # 0.06674994, 0.06909275
    fit = model.fit(cov_type="HAC", cov_kwds={{"maxlags": 3, "use_correction": factor}})
    print(fit.bse["idle"])
""",
    ),
}


# ----- what each page says besides


@dataclasses.dataclass
class Sheet:
    name: str           # its folder in docs/
    short: str          # in the list of the twelve
    title: str          # what somebody would look for
    heading: str        # what differs, with its numbers
    summary: str        # for whoever sees only this
    lede: str
    which: list         # which one to use, one paragraph each
    say: list           # how to write each one in a paper: that of the key, and then the others
    also: tuple = ()    # what else moves the number: a title and its paragraphs


SHEETS = {
    "cox_regression": Sheet(
        name="cox-regression-ties", short="Cox regression",
        title="Cox regression: why R, SAS and Stata give different results",
        heading="Cox regression: −1.572 in R, −1.509 in SAS and Stata",
        summary="Same patients, same model, two numbers. R handles ties in Efron’s way, SAS "
                "and Stata in Breslow’s. What to write in each to get the number of the "
                "other.",
        lede="Nobody made a mistake. When several patients have the event at the same time, each "
             "program follows a rule of its own. One option makes them agree.",
        which=[
            "With few ties it hardly matters: the four numbers come together. With many, prefer "
            "Efron’s to Breslow’s. In <a href=\"https://pubmed.ncbi.nlm.nih.gov/9333345/\">a "
            "simulation with few, some and many ties</a>, Breslow’s gave less than the true "
            "coefficient, the more so the more ties there were, and Efron’s stayed within 2%.",
            "If time itself comes in steps, such as yearly visits, Cox’s own way fits the question "
            "better. Its coefficient is then the logarithm of an odds ratio, and not of a hazard "
            "ratio.",
            "To repeat an older result, use the one that it used.",
        ],
        say=[
            "Ties were handled with Efron’s method.",
            "Ties were handled with Breslow’s method.",
            "Ties were handled with Cox’s exact partial likelihood, for discrete time.",
            "Ties were handled with the exact marginal likelihood.",
        ],
    ),
    "icc_agreement": Sheet(
        name="intraclass-correlation-icc", short="Intraclass correlation",
        title="Intraclass correlation (ICC): why SPSS, Stata and R give different results",
        heading="One table of scores, and an ICC of 0.290, 0.715 or 0.166",
        summary="For the same scores, Stata gives an ICC of 0.290, SPSS 0.715 and irr in R "
                "0.166. Which form each one starts with, and what to write to get the "
                "others.",
        lede="Each program starts with another form of the coefficient. SPSS forgives a judge who "
             "always scores lower, Stata does not, and irr in R supposes that each subject had "
             "other judges.",
        which=[
            "Two questions decide it. Did the same judges score every subject? If each one had "
            "other judges, it is the one-way form.",
            "If they were the same, does it matter that one of them always scores lower? If "
            "somebody will use the score itself, as with a cut-off, it does: absolute agreement. "
            "If only the order of the subjects counts, it does not: consistency.",
            "Then say whether the number is for one judge or for the average of several. For the "
            "average of these four, the same three forms give 0.620, 0.909 and 0.443.",
            "Whether the judges are the only ones that matter, or a sample of many, changes what "
            "you can conclude from the number, and not the number.",
        ],
        say=[
            "Agreement was measured with the intraclass correlation for absolute agreement of a "
            "single judge, two-way, ICC(2,1).",
            "Agreement was measured with the intraclass correlation for consistency of a single "
            "judge, two-way, ICC(3,1).",
            "Agreement was measured with the one-way intraclass correlation of a single judge, "
            "ICC(1,1).",
        ],
    ),
    "random_effects": Sheet(
        name="random-effects-meta-analysis", short="Random effects",
        title="Random-effects meta-analysis: why metafor, Stata and statsmodels do not agree",
        heading="Random effects: 0.358, 0.360 or 0.366, and three intervals",
        summary="DerSimonian-Laird, REML and Paule-Mandel give other numbers. Which one "
                "metafor, Stata and statsmodels use by default, and how to change it.",
        lede="All three pool the same six studies. What changes is how they estimate the variance "
             "between studies. The effect hardly moves, and its interval moves more: from 0.15 to "
             "0.56 in the textbook, and from 0.19 to 0.55 in statsmodels.",
        which=[
            "If nothing ties you to an older result, REML. "
            "<a href=\"https://pubmed.ncbi.nlm.nih.gov/30067315/\">A simulation of nine "
            "estimators</a> recommends it over the others, and it is what metafor and Stata do by "
            "default.",
            "DerSimonian and Laird’s has been the usual one for decades. Use it to repeat an older "
            "meta-analysis.",
            "With few studies, none of them says for sure how far apart the true effects are. "
            "<a href=\"https://pubmed.ncbi.nlm.nih.gov/24548571/\">Simulations</a> recommend the "
            "error of Hartung and Knapp then. It is <code>test = \"knha\"</code> in metafor and "
            "<code>se(khartung)</code> in Stata. With these six studies and the variance of "
            "DerSimonian and Laird, the interval goes from 0.13 to 0.59.",
        ],
        say=[
            "Studies were pooled with random effects, and the variance between them was estimated "
            "by the method of DerSimonian and Laird.",
            "Studies were pooled with random effects, and the variance between them was estimated "
            "by restricted maximum likelihood (REML).",
            "Studies were pooled with random effects, and the variance between them was estimated "
            "by the method of Paule and Mandel.",
        ],
        also=("Careful with statsmodels", [
            "With <code>method_re=\"dl\"</code>, versions 0.12 to 0.15.0 can give a variance "
            "between studies below zero. It happens when the studies differ less than chance alone "
            "would make them differ, where the method says 0. The standard error is then wrong, "
            "nine times in ten too small, and as a rule nothing warns of it.",
            "Look at <code>tau2</code>. If it is below 0, the right answer is that of the fixed "
            "effect: <code>mean_effect_fe</code> and <code>sd_eff_w_fe</code>. It was "
            "<a href=\"https://github.com/statsmodels/statsmodels/issues/10520\">reported and "
            "corrected</a> in October 2026, and on 25 December there was still no version with the "
            "correction.",
        ]),
    ),
    "kaplan_meier": Sheet(
        name="kaplan-meier-standard-error", short="Kaplan-Meier",
        title="Kaplan-Meier in R: why survfit()$std.err is not Greenwood’s standard error",
        heading="Two columns called std.err: 0.076 and 0.089",
        summary="survfit()$std.err is the error of the logarithm of the curve, and "
                "summary() gives Greenwood’s. And why R, SAS and Stata give other "
                "intervals.",
        lede="R keeps one and prints the other, with the same name. The one it keeps is the error "
             "of the logarithm of the curve. The one it prints is that of the curve.",
        which=[
            "To report the curve with its error, Greenwood’s. The other one is a step on the way "
            "to the interval. Multiply it by the curve and you have Greenwood’s: 0.0891 × 0.857 = "
            "0.0764.",
        ],
        say=[
            "Standard errors of the survival curve come from Greenwood’s formula.",
            None,
        ],
        also=("The interval has a choice of its own", [
            "In week 6, R gives an interval of 95% from 0.720 to 1. It works it out on the "
            "logarithm of the curve. SAS and Stata work it out on the logarithm of minus that "
            "logarithm, and give 0.620 to 0.952.",
            "To get theirs in R, write <code>survfit(…, conf.type = \"log-log\")</code>.",
        ]),
    ),
    "logrank_test": Sheet(
        name="log-rank-test", short="Log-rank test",
        title="Log-rank test by hand: why it does not match R, SAS or Python",
        heading="The log-rank test: 16.79 by program, 15.23 by hand",
        summary="The short form, the sum of (observed − expected)² / expected, never gives "
                "more than the program, which uses the exact variance. With the code.",
        lede="Both are the log-rank test. The one for hand calculation skips the variance of each "
             "date, and it never gives more than the other.",
        which=[
            "The one from the program. The short form errs on the side of caution, so if it finds "
            "a difference the exact one finds it too. It is good for learning, and for a check "
            "with a pencil.",
        ],
        say=[
            "The two groups were compared with the log-rank test.",
            None,
        ],
    ),
    "mantel_haenszel": Sheet(
        name="mantel-haenszel-odds-ratio", short="Mantel-Haenszel",
        title="Mantel-Haenszel odds ratio: the order of the table decides which one you get",
        heading="Mantel-Haenszel: an odds ratio of 0.905, or of 1.105",
        summary="It is one result, read from each side: 1 / 0.905 = 1.105. Which one R or "
                "Python gives depends on the order of the table. How to turn it around.",
        lede="Same table, same method. One compares the men with the women, and the other the "
             "women with the men.",
        which=[
            "Either, if you say who is compared with whom. Both programs put the first column over "
            "the second, for the outcome of the first row. Look at which ones those are in your "
            "table.",
            "The interval turns around with it, and its ends change places: from 0.772 to 1.060 "
            "for the men, and from 0.943 to 1.295 for the women.",
        ],
        say=[
            "Within departments, the odds of admission of the men were 0.905 times those of the "
            "women (Mantel-Haenszel).",
            "Within departments, the odds of admission of the women were 1.105 times those of the "
            "men (Mantel-Haenszel).",
        ],
    ),
    "ols_cluster": Sheet(
        name="clustered-standard-errors", short="Clustered errors",
        title="Clustered standard errors: why R, Stata and Python give different numbers",
        heading="Clustered by year: 0.0334 with the factor, 0.0317 without it",
        summary="Stata, statsmodels, sandwich and fixest correct for having few groups, and "
                "linearmodels does not. What to write in each one to get each number.",
        lede="Same rows, same regression, ten years as groups. Most programs correct for having "
             "few groups. linearmodels, in Python, does not unless you ask.",
        which=[
            "With the factor. Without it the errors come out too small, and more so with fewer "
            "groups. Here, with ten years, 5%. Clustered by firm, with 500 groups, 0.1%.",
            "With few groups the factor is not enough. "
            "<a href=\"https://doi.org/10.1162/rest.90.3.414\">Cameron, Gelbach and Miller</a> "
            "found that with five to thirty of them the usual tests find too many effects that are "
            "not there, and they propose a bootstrap.",
        ],
        say=[
            "Standard errors are clustered by year, with the correction G / (G − 1) × (N − 1) / "
            "(N − K) for few clusters.",
            "Standard errors are clustered by year, without a correction for few clusters.",
        ],
        also=("With fixed effects, look at what K counts", [
            "Say that each person has a fixed effect, and the errors are clustered by person or by "
            "something larger. <code>xtreg, fe</code>, <code>reghdfe</code>, <code>feols</code>, "
            "<code>felm</code> and <code>pyfixest</code> leave those effects out of K. "
            "<code>areg</code> and <code>didregress</code> in Stata count them, and so do "
            "<code>lm</code> and statsmodels when each one goes in as a dummy.",
            "The coefficient is the same, and the error is not. On made-up data of 500 counties "
            f'over five years, <a href="{STATA_18}">Stata 18 gave</a> 0.0058 with '
            "<code>xtdidregress</code> and 0.0065 with <code>didregress</code>. With two rows for "
            "each person, the second is 1.41 times the first.",
            "<a href=\"https://doi.org/10.3368/jhr.50.2.317\">Cameron and Miller</a> recommend "
            "leaving them out. In statsmodels, multiply the error by √((N − K) / (N − K + F)), "
            "where F is the number of fixed effects inside the groups, less 1.",
            "After a logit, Stata and sandwich multiply by G / (G − 1) only. statsmodels and "
            "<code>feglm</code> multiply by (N − 1) / (N − K) too.",
            f'If your number comes from Stata and you work in R, <a href="{CODE}/blob/main/keys/'
            'stata_in_r.md">one table</a> has the call for each command, also with instruments.',
        ]),
    ),
    "ols_two_way_cluster": Sheet(
        name="two-way-clustered-standard-errors", short="Two-way clustered errors",
        title="Two-way clustered standard errors: why Stata, fixest and ivreg2 differ",
        heading="Clustered by firm and year: 0.0536, 0.0553 or 0.0525",
        summary="Stata 18, sandwich and statsmodels correct each part of the variance, reghdfe "
                "and fixest use one factor for the three, and ivreg2 none. How to get each one.",
        lede="All of them add the variance by firm to that by year and take away that by both. "
             "They part in how they correct for having few groups.",
        which=[
            "Either of the first two, if you say which. The single factor of reghdfe and fixest is "
            "the more cautious one here. The other is that of Petersen’s program, and of Stata’s "
            "own command since version 18.",
            "In Stata it depends on the command. By their formulas, on these data "
            "<code>regress</code> gives 0.0536, <code>reghdfe</code> 0.0553, and "
            "<code>ivreg2</code> 0.0525 unless you add <code>small</code>. So in the paper name the "
            "command, and not only Stata.",
            f'We do not have Stata, but we compared these formulas with <a href="{STATA_18}">what '
            "Stata 18 gave the authors of StatsPAI</a> on other data. <code>regress</code>, "
            "<code>reghdfe</code> and <code>ivreg2</code> do what is said here.",
            "Without any factor the error comes out too small. There are only ten years, however "
            "many firms there may be.",
            "With very few groups in one of the two, such as six years, look twice. The variance can "
            "come out below zero, and each program does something else then. <code>ivreg2</code> "
            "gives no error, and that of Stata’s <code>areg</code> can change with the units of the "
            f'other variables: in <a href="{STATA_18}#with-few-groups-in-one-of-the-groupings">an '
            "example from Stata 18</a> it goes from 0.0099 to "
            "0.00098 when another variable is multiplied by 1,000.",
        ],
        say=[
            "Standard errors are clustered by firm and by year, and each part of the variance has "
            "its own correction for few clusters.",
            "Standard errors are clustered by firm and by year, with one correction for few "
            "clusters, that of the dimension with fewer of them.",
            "Standard errors are clustered by firm and by year, without a correction for few "
            "clusters.",
        ],
    ),
    "newey_west": Sheet(
        name="newey-west-standard-errors", short="Newey-West errors",
        title="Newey-West standard errors: why R, Stata and Python give different numbers",
        heading="Newey-West: 0.0691 in Stata, 0.0747 in R and 0.0667 in Python",
        summary="Stata adds a factor for short series, and NeweyWest() in R prewhitens "
                "first. What to write in R and Python to get the number of Stata.",
        lede="Same thirty rows, same 3 lags, three standard errors. Two options of "
             "<code>NeweyWest()</code> give the number of Stata.",
        which=[
            "The factor only matters in short series. With these 30 periods it is 3.5%, and with "
            "300 it would be 0.3%.",
            "Prewhitening is another estimator, meant for series in which each period carries a "
            "good part of the one before "
            "(<a href=\"https://doi.org/10.2307/2951574\">Andrews and Monahan, 1992</a>). If you "
            "use it, say so: whoever repeats your work in Stata will not find your number.",
            "Give the lags yourself. If nobody does, <code>NeweyWest()</code> picks them, and here "
            "it gives a fourth number, 0.0590.",
        ],
        say=[
            "Standard errors are those of Newey and West with 3 lags and the factor N / (N − K).",
            "Standard errors are those of Newey and West with 3 lags, without a correction for "
            "small samples.",
            "Standard errors are those of Newey and West with 3 lags, after prewhitening.",
        ],
    ),
    "mack_chain_ladder": Sheet(
        name="mack-chain-ladder-standard-error", short="Mack chain ladder",
        title="Mack chain ladder: why ChainLadder does not give Mack’s standard error",
        heading="Mack’s standard error: 206 by his rule, 143 in ChainLadder",
        summary="Mack wrote a rule for the last variance of the triangle. ChainLadder in R "
                "and chainladder in Python use another. The option that gives Mack’s "
                "numbers.",
        lede="The reserve is the same, 154. Its error is not, because the last step of a triangle "
             "has been seen only once, and a variance needs two.",
        which=[
            "To match Mack’s articles, or a report that follows them, his own rule. In this "
            "triangle it moves the oldest of these years by 44%, and the whole reserve by 0.1%: "
            "26,909 against 26,881.",
            "Read the warnings. When the straight line does not fit, ChainLadder takes Mack’s rule "
            "on its own, and only a warning tells you. It happens with <code>UKMotor</code>, one "
            "of the triangles that come with the package.",
        ],
        say=[
            "Standard errors are those of Mack’s method, with his rule for the last variance "
            "parameter.",
            "Standard errors are those of Mack’s method, with the last variance parameter from a "
            "log-linear regression.",
        ],
    ),
    "one_year_reserve_risk": Sheet(
        name="merz-wuthrich-one-year-reserve-risk", short="One-year reserve risk",
        title="Merz-Wüthrich in R: why CDR() does not give the numbers of the paper",
        heading="One-year reserve risk: 566 in the paper, 1,578 in ChainLadder",
        summary="CDR() takes the last variance of the triangle from a straight line, and "
                "the paper used Mack’s rule. The option that gives the numbers of the "
                "paper.",
        lede="Same triangle, same formula. One number is almost three times the other, and all of "
             "it comes from a variance that the triangle cannot tell.",
        which=[
            "To match the article, Mack’s rule. It is an option of <code>MackChainLadder()</code>, "
            "and not of <code>CDR()</code>.",
            "The gap is in the oldest years. For the whole reserve it is 0.3%: 81,081 against "
            "81,337.",
        ],
        say=[
            "One-year risk is that of Merz and Wüthrich, with Mack’s rule for the last variance "
            "parameter.",
            "One-year risk is that of Merz and Wüthrich, with the last variance parameter from a "
            "log-linear regression.",
        ],
    ),
    "buhlmann_straub": Sheet(
        name="buhlmann-straub-credibility", short="Bühlmann-Straub",
        title="Bühlmann-Straub credibility in R: three collective premiums from one table",
        heading="Bühlmann-Straub: a collective premium of 1,684, 1,689 or 1,865",
        summary="actuar weights the states by credibility, and Loss Data Analytics by "
                "volume. And the variance between them can go once or by iteration. Code in "
                "R.",
        lede="The three start from one table: five states over twelve quarters. They differ in who "
             "weighs more in the average, and in how the variance between states is worked out.",
        which=[
            "To mix the experience of each state with the collective, the average weighted by "
            "credibility. It is the one that the theory asks for, and what actuar gives. The one "
            "weighted by volume is the average claim of the whole portfolio, and answers another "
            "question.",
            "Once or by iteration hardly matters here: 1,684 against 1,689.",
        ],
        say=[
            "Premiums are those of Bühlmann and Straub, with the collective premium weighted by "
            "credibility and unbiased estimates of the variances.",
            "Premiums are those of Bühlmann and Straub, with the collective premium weighted by "
            "volume.",
            "Premiums are those of Bühlmann and Straub, with the variance between states estimated "
            "by iteration (Bichsel and Straub).",
        ],
    ),
}

ORDER = [
    "cox_regression", "kaplan_meier", "logrank_test", "icc_agreement", "random_effects",
    "mantel_haenszel", "ols_cluster", "ols_two_way_cluster", "newey_west", "mack_chain_ladder",
    "one_year_reserve_risk", "buhlmann_straub",
]


def question(method):
    """As in the exam, but with the answers in the order of the bank: first that of the key."""
    asked = (QUESTIONS | MORE)[method]
    names = [answer.name for answer in asked.answers]
    known = one_question(method, asked)
    known["answers"].sort(key=lambda answer: names.index(answer["name"]))
    return known


# ----- the pencil and the red, as in page.js


def chance(seed):
    state = seed * 2654435761 % 2**32
    while True:
        state = (state + 0x6D2B79F5) % 2**32
        t = (state ^ state >> 15) * (1 | state) % 2**32
        t = (t + (t ^ t >> 7) * (61 | t) % 2**32) % 2**32 ^ t
        yield ((t ^ t >> 14) % 2**32) / 2**32


def oval(letter, seed, marked=True):
    random, points, strokes = chance(seed + 1), [], 11
    for i in range(strokes + 1):
        across = -0.93 + 1.86 * i / strokes
        half = (1 - across * across) ** 0.5 * (0.92 + 0.2 * next(random))
        x = 19 + 15.2 * across + (next(random) - 0.5) * 1.4 + (1.6 if i % 2 else -1.6)
        points.append(f"{x:.1f} {12 + 9.4 * half * (-1 if i % 2 else 1):.1f}")
    lead = f'<path class="lead" pathLength="1" d="M{"L".join(points)}"/>' if marked else ""
    return (
        '<svg class="oval" width="38" height="24" viewBox="0 0 38 24" aria-hidden="true">'
        f'<ellipse cx="19" cy="12" rx="16" ry="10"/><text x="19" y="12.6">{letter}</text>{lead}'
        "</svg>"
    )


TICK = ('<svg class="tick" width="26" height="26" viewBox="0 0 28 28" aria-hidden="true">'
        '<path pathLength="1" d="M3 15.5C6 18 8 21 10 25C13 16 18 8 26 2"/></svg>')

# ----- the page


def safe(text):
    return html.escape(text, quote=False)


def paragraphs(texts):
    return "\n".join(f"  <p>{text}</p>" for text in texts)


def copied(name, text, tag="pre", label="Copy it"):
    return (f'<{tag} id="{name}">{safe(text)}</{tag}>\n'
            f'  <button type="button" class="copy" data-copy="#{name}">{label}</button>')


def one_answer(i, answer):
    lines = "".join(
        f'\n      <tr><th scope="row">{safe(line["program"])}</th><td><code>{safe(line["parts"][0])}'
        + (f'<mark>{safe(line["parts"][1])}</mark>' if line["parts"][1] else "")
        + f'{safe(line["parts"][2])}</code></td></tr>' for line in answer["write"]
    )
    return f"""    <li>
      <p class="answer">{oval(LETTERS[i], i)}<span class="value">{answer["text"]}</span></p>
      {TICK}
      <p class="verdict">Right, {safe(answer["right"])}.</p>
      <div class="how">
      <h3>{safe(answer["name"])}</h3>
      <table class="write">{lines}
      </table>
      </div>
    </li>"""


MANUALS = {                                      # behind the calls that `options.py` does not have
    "kaplan_meier": {"SAS": "https://support.sas.com/documentation/onlinedoc/stat/131/lifetest.pdf",
                     "Stata": "https://www.stata.com/manuals/ststs.pdf"},
    "logrank_test": {"SAS": "https://support.sas.com/documentation/onlinedoc/stat/131/lifetest.pdf"},
}


def where_from(method):
    """Which versions we ran, and the manuals behind the rest."""
    ran, read = {}, dict(MANUALS.get(method, {}))
    for row in rows():
        if row["method"] == method:
            if row["source"].startswith("We ran "):
                ran[row["source"].removeprefix("We ran ").rstrip(".")] = True
            else:
                read[row["program"]] = re.split(r",? ", row["source"])[0]
    text = "We ran the R and the Python" if question(method)["python"] else "We ran the R"
    text += f" of this page: {', '.join(ran)}. " if ran else " of this page. "
    if read:
        names = [f'<a href="{url}">{name}</a>' for name, url in read.items()]
        text += f"What it says of {listed(names)} comes from what they publish. "
    return text


def one_sheet(method):
    sheet, known, n = SHEETS[method], question(method), ORDER.index(method) + 1
    url = f"{SITE}{sheet.name}/"
    title, summary = html.escape(sheet.title), html.escape(sheet.summary)
    said = [(answer["text"], words)
            for answer, words in zip(known["answers"], sheet.say, strict=True) if words]
    about = json.dumps({
        "@context": "https://schema.org", "@type": "TechArticle", "headline": sheet.title,
        "description": sheet.summary, "url": url, "image": f"{SITE}cover.png", "inLanguage": "en",
        "author": {"@type": "Person", "name": "Juan Torres", "url": CODE.rsplit("/", 1)[0]},
        "isPartOf": {"@type": "WebSite", "name": "Every answer is right", "url": SITE},
    }, ensure_ascii=False)
    others = "".join(
        f'\n      <li{" class=now" if other == method else ""}><span class="n">{i + 1}</span>'
        f'{oval("", 7 * i, other == method)}'
        + (f'<span aria-current="page">{safe(SHEETS[other].short)}</span>' if other == method
           else f'<a href="../{SHEETS[other].name}/">{safe(SHEETS[other].short)}</a>') + "</li>"
        for i, other in enumerate(ORDER)
    )
    code = "\n".join(
        f"  <h3>In {language}</h3>\n  {copied(f'in-{key}', known[key], label=f'Copy the {language}')}"
        for key, language in (("r", "R"), ("python", "Python")) if known[key]
    )
    why = safe(known["why"]).replace(    # on its own, a sheet has no question before
        "the question before", f'<a href="../{SHEETS[ORDER[n - 2]].name}/">the question before</a>')
    also = f"\n\n  <h2>{sheet.also[0]}</h2>\n{paragraphs(sheet.also[1])}" if sheet.also else ""
    adds = any(line["parts"][1] for answer in known["answers"] for line in answer["write"])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{summary}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Every answer is right">
<meta property="og:title" content="{html.escape(sheet.heading)}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}cover.png">
<meta property="og:image:alt" content="A test question with four answers, all of them marked and all of them right">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cellipse cx='15' cy='19' rx='13' ry='9' fill='%233e4045'/%3E%3Cpath d='M9 17l6 7L29 4' fill='none' stroke='%23c9181e' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">
<link rel="preload" href="../fonts/schola-bold.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../fonts/schola-regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../page.css">
<script type="application/ld+json">{about}</script>
</head>
<body>
<main class="exam one">

<article class="booklet">
  <p class="exam-name"><a href="../">Every answer is right</a></p>
  <h1>{safe(sheet.heading)}</h1>
  <p class="lede">{sheet.lede}</p>

  <p class="ask"><b>{n}.</b> {safe(known["ask"])}</p>
  <ol class="answers">
{chr(10).join(one_answer(i, answer) for i, answer in enumerate(known["answers"]))}
  </ol>{'''
  <p class="note">On green, what you have to add to the call.</p>''' if adds else ""}

  <h2>Why they part</h2>
  <p>{why}</p>

  <h2>Which one to use</h2>
{paragraphs(sheet.which)}

  <h2>How to say it in a paper</h2>
  <dl class="say-it">
{chr(10).join(f'    <div><dt>{text}</dt><dd>{safe(words)}</dd></div>' for text, words in said)}
  </dl>
  <p class="note">Add the name and the version of your program.</p>{also}

  <h2>Run it</h2>
{code}

  <h2>Check your own function</h2>
  <p>The published numbers of this method, the other conventions and the laws that hold on any data are in <a href="{CODE}/blob/main/keys/{method}/ANSWER_KEY.md">its answer key</a>. <a href="{CODE}#use-it">One line in a test</a> compares your function with it.</p>

  <p class="note">The data, and one of these answers, as printed by <a href="{known["source"][1]}">{safe(known["source"][0])}</a>. {where_from(method)}If a number is wrong, <a href="{CODE}/issues/new">tell me</a>.</p>
  <p class="note">Your two numbers are not here? <a href="{CODE}/issues/new">Write them to me</a> with the data, or with where to get them. When I find the reason, it goes on this sheet. Juan Torres, Bogotá.</p>
</article>

<nav class="sheet" aria-labelledby="sheet-title">
  <div class="stay">
  <header>
    <h2 id="sheet-title">Twelve questions</h2>
    <p>One sheet for each.</p>
  </header>
  <ol class="rows">{others}
  </ol>
  <p class="sit"><a href="../">Take the exam</a></p>
  </div>
</nav>

</main>
<script>
document.addEventListener("click", event => {{
  const button = event.target.closest("[data-copy]");
  if (!button) return;
  navigator.clipboard.writeText(document.querySelector(button.dataset.copy).textContent).then(() => {{
    const before = button.textContent;
    button.textContent = "Copied";
    setTimeout(() => {{ button.textContent = before; }}, 1600);
  }});
}});
</script>
</body>
</html>
"""


START, STOP = "<!-- the sheets -->", "<!-- / the sheets -->"


def in_the_index():
    """docs/index.html, with the list of the twelve between its two marks."""
    text = (DOCS / "index.html").read_text(encoding="utf-8")
    before, rest = text.split(START)
    after = rest.split(STOP)[1]
    items = "".join(
        f'\n    <li><a data-id="{method}" href="{SHEETS[method].name}/">'
        f'{safe(SHEETS[method].heading)}</a></li>'
        for method in ORDER
    )
    return f'{before}{START}\n  <ol class="titles">{items}\n  </ol>\n  {STOP}{after}'


def files():
    """Every file that this program writes: its path in docs/ -> its text."""
    out = {f"{SHEETS[method].name}/index.html": one_sheet(method) for method in ORDER}
    out["index.html"] = in_the_index()
    urls = [SITE] + [f"{SITE}{SHEETS[method].name}/" for method in ORDER]
    out["sitemap.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{url}</loc></url>\n" for url in urls) + "</urlset>\n"
    )
    out[f"{INDEXNOW}.txt"] = INDEXNOW
    return out


def main(arguments):
    if "--run" in arguments:
        return run(MORE)
    for name, text in files().items():
        path = DOCS / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(ORDER)} sheets, their list in index.html and sitemap.xml")


if __name__ == "__main__":
    main(sys.argv[1:])
