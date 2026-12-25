"""Questions with a known answer, to test an assistant that answers and does not write code.

    python -m bank.questions        keys/questions.csv

There are three kinds. `number` gives the data, says which convention to follow and asks for a
number that the source prints. `default` asks what a program does when nobody tells it otherwise.
`match` asks what to add in one program to get the number of another.

Each answer is a whole line, so that it is enough to look for it in what the assistant said. For
a number, the column `instead` says what other accepted ways would give, so that an answer to
another question can be told from a wrong one.
"""

import csv

import numpy as np

from .check import call
from .conventions import CONVENTIONS
from .entries import ENTRIES
from .options import DEFAULTS, LABELS, ROOT, measured
from .options import rows as options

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


# ----- what to ask about the default of a program

WHICH = {
    "cox_regression": "How does it treat those who have the event at the same time?",
    "icc_agreement":
        "Which intraclass correlation does it give: of one way, or of two ways and then of "
        "absolute agreement or of consistency?",
    "random_effects": "How does it estimate the variance between studies?",
    "ols_cluster":
        "Does it multiply the variance by the factor G/(G-1) (N-1)/(N-K), for few groups?",
    "ols_two_way_cluster":
        "The variance has three parts: by the first grouping, by the second and by both at once. "
        "Which factor for few groups does it use: one for each part, the same for the three, or "
        "none?",
    "newey_west":
        "Besides the weights of Bartlett, does it multiply the variance by the factor N/(N-K), "
        "does it whiten the series first, or does it do nothing else?",
    "mack_chain_ladder":
        "How does it get the last variance parameter, for which there is only one factor: by "
        "Mack's own rule, the smallest of three, or by a log-linear regression on the others?",
    "one_year_reserve_risk":
        "How does it get the last variance parameter, for which there is only one factor: by "
        "Mack's own rule, the smallest of three, or by a log-linear regression on the others?",
    "buhlmann_straub":
        "How does it weight the average of the groups to get the collective premium: by "
        "credibility or by volume?",
}


# ----- the same number in another program: method, the program of a colleague, what they added to
# ----- the call of DEFAULTS and how it looks with it, and the program that I have

R_EXACT = ("survival", 'ties = "exact"', 'coxph(Surv(time, event) ~ x, ties = "exact")')
SAS_EXACT = ("SAS", "TIES=EXACT", "PROC PHREG; MODEL time*event(0) = x / TIES=EXACT;")
MATCHES = [
    ("cox_regression", "SAS", "survival"),
    ("cox_regression", "survival", "SAS"),
    ("cox_regression", R_EXACT, "SAS"),
    ("cox_regression", SAS_EXACT, "survival"),
    ("cox_regression", R_EXACT, "Stata"),
    ("cox_regression", SAS_EXACT, "Stata"),
    ("cox_regression", "Stata", "lifelines"),
    ("cox_regression", "survival", "statsmodels"),
    ("cox_regression", "Stata", "scikit-survival"),
    ("icc_agreement", "SPSS", "irr"),
    ("icc_agreement", "Stata", "irr"),
    ("icc_agreement", "irr", "SPSS"),
    ("icc_agreement", "SPSS", "Stata"),
    ("icc_agreement", "irr", "Stata"),
    ("random_effects", "statsmodels", "metafor"),
    ("random_effects", "metafor", "statsmodels"),
    ("random_effects", "Stata", "metafor"),
    ("random_effects", "statsmodels", "Stata"),
    ("random_effects", ("metafor", 'method = "DL"', 'rma(yi, vi, method = "DL")'), "statsmodels"),
    ("ols_cluster", "fixest", "linearmodels"),
    ("ols_cluster", "statsmodels", "sandwich"),
    ("ols_two_way_cluster", "sandwich", "fixest"),
    ("ols_two_way_cluster", "fixest", "pyfixest"),
    ("newey_west", "Stata", "sandwich"),
    ("newey_west", "statsmodels", "sandwich"),
    ("newey_west", "Stata", "statsmodels"),
    ("newey_west", "Stata", "linearmodels"),
    ("mack_chain_ladder", "ChainLadder", "chainladder"),
    ("mack_chain_ladder",
     ("ChainLadder", 'est.sigma = "Mack"', 'MackChainLadder(triangle, est.sigma = "Mack")'),
     "chainladder"),
]

# ----- options that exist, or that somebody would try, and do not give the number

DECOYS = {
    ("cox_regression", "lifelines"): ['baseline_estimation_method="breslow"'],
    ("cox_regression", "statsmodels"): ['ties="exact"'],
    ("cox_regression", "scikit-survival"): ['ties="exact"'],
    ("random_effects", "metafor"): ['method = "HE"'],
    ("random_effects", "statsmodels"): ['method_re="reml"'],
    ("random_effects", "Stata"): ["random(hedges)"],
    ("ols_cluster", "sandwich"): ['type = "HC3"'],
    ("ols_cluster", "linearmodels"): ['cov_type="robust"'],
    ("newey_west", "sandwich"): ["adjust = TRUE"],
    ("newey_west", "statsmodels"): ["use_t=True"],
    ("newey_west", "linearmodels"): ['kernel="bartlett"'],
    ("mack_chain_ladder", "chainladder"): ['average="simple"'],
}
NOTHING = "nothing: as it is, it follows the same rule"
NO_WAY = "it has no option for that"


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


def full_name(program, language):
    return program if program == language else f"the {language} package {program}"


def default(name, program, code, answer, source=None):
    """A question about what a program does when nobody tells it otherwise."""
    where = program
    if source is None:
        row = measured()[name, program]
        where = full_name(program, row["language"])
        source = f"We ran {program} {row['version']} on the published example of the key."
    answers = ", ".join(sorted(LABELS[name], key=str.lower))
    return {
        "method": name, "kind": "default", "target": f"ANSWER: {answer}",
        "input": f"In {where}, somebody writes `{code}` and no other option. {WHICH[name]} End "
                 f"with a line that says ANSWER: and one of these, and nothing else: {answers}.",
        "instead": "", "source": source,
    }


def match(name, theirs, mine):
    """A question about what to add to one program to get the number of another."""
    program, added, code = theirs if isinstance(theirs, tuple) else (theirs, "", None)
    calls = {(row["program"], row["add"]): row for row in options() if row["method"] == name}
    other, own = calls[program, added], calls[mine, ""]
    offered = {row["add"]: row["place"] for row in calls.values() if row["program"] == mine}
    del offered[""]
    choices = sorted([*offered, *DECOYS.get((name, mine), [])]) + [NOTHING, NO_WAY]
    if own["place"] == other["place"]:
        answer = NOTHING
    else:
        answer = next((add for add, place in offered.items() if place == other["place"]), NO_WAY)
    letters = dict(zip("ABCDEFGH", choices))
    lines = "".join(
        f"{letter}) {choice if choice in (NOTHING, NO_WAY) else f'`{choice}`'}\n"
        for letter, choice in letters.items()
    )
    letter = next(letter for letter, choice in letters.items() if choice == answer)
    source = other["source"] if other["source"] == own["source"] else (
        f"{other['source'].rstrip('.')}; {own['source']}"
    )
    return {
        "method": name, "kind": "match", "target": f"ANSWER: {letter}",
        "input": f"A colleague works with {full_name(program, other['language'])} and runs "
                 f"`{code or other['call']}`. I have the same data and work with "
                 f"{full_name(mine, own['language'])}, with `{own['call']}`. What do I have to "
                 f"add to get the same numbers?\n\n{lines}\nEnd with a line that says ANSWER: and "
                 "the letter, and nothing else.",
        "instead": "", "source": source,
    }


def questions():
    rows = [number(*one) for one in NUMBERS] + [default(*one) for one in DEFAULTS]
    rows += [match(*one) for one in MATCHES]
    return [{"id": f"q{i:02d}", **row} for i, row in enumerate(rows, 1)]


def main():
    rows = questions()
    with open(FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    kinds = [row["kind"] for row in rows]
    print(f"{FILE.name}: {len(rows)} questions, {kinds.count('number')} with a published number, "
          f"{kinds.count('default')} about what a program does by default and "
          f"{kinds.count('match')} about how to get the number of another")


if __name__ == "__main__":
    main()
