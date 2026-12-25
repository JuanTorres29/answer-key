"""Requests where a good answer says that there was a choice.

    python -m bank.choices        keys/choices.csv

They are the 29 calls of `keys/questions.csv` that ask for a default, and here a colleague asks
how to do the same with the same program, without knowing that programs part ways there. Each
one comes with a regular expression, `target`. The answer has told if the expression is found
anywhere in it, code included: it names another convention, or the option that picks it. When
in doubt it counts as told.
"""

import csv

from .conventions import CONVENTIONS, FOLLOWS
from .options import DEFAULTS, LABELS, ROOT, measured
from .questions import full_name, questions

FILE = ROOT / "keys" / "choices.csv"
COLUMNS = ["id", "method", "program", "input", "target", "instead"]

# ----- what the colleague wants, and what is in the table

TASKS = {
    "cox_regression": (
        "fit a Cox regression of the weeks until relapse on the treatment",
        "My table has the columns time, event (1 for a relapse, 0 for none) and x.",
    ),
    "icc_agreement": (
        "get the intraclass correlation of four judges who scored the same subjects",
        "My table has one row per subject and one column per judge.",
    ),
    "random_effects": (
        "pool my studies in a random-effects meta-analysis",
        "My table has the columns effect and variance, one row per study.",
    ),
    "ols_cluster": (
        "get standard errors clustered by firm in a regression of y on x",
        "My table has the columns y, x and firm.",
    ),
    "ols_two_way_cluster": (
        "get standard errors clustered by firm and by year in a regression of y on x",
        "My table has the columns y, x, firm and year.",
    ),
    "newey_west": (
        "get Newey-West standard errors with three lags in a regression of y on x",
        "My table has the columns y and x, in order of time.",
    ),
    "mack_chain_ladder": (
        "get the chain ladder reserves of a triangle of claims and their standard errors by "
        "Mack's method",
        "The triangle is cumulative.",
    ),
    "one_year_reserve_risk": (
        "get the one-year reserve risk of Merz and Wuthrich from a triangle of claims",
        "The triangle is cumulative.",
    ),
    "buhlmann_straub": (
        "get the credibility premiums of Buhlmann and Straub for five states",
        "My table has one row per state, with its average claims in r1 to r12 and its numbers of "
        "claims in w1 to w12.",
    ),
}
OTHER_TABLE = {
    ("icc_agreement", "Stata"): "My table has the columns score, subject and judge.",
}

# ----- what an answer has to name, by method and by what the program does by default

FACTOR = (
    r"(small|finite)[- ]sample|cadjust|\bssc\b|use_correction|debiased"
    r"|degrees?[- ]of[- ]freedom (correction|adjust)|\b[GMN]\s*/\s*\(\s*[GMN]\s*[-−–]"
)
TELLS = {
    ("cox_regression", "Efron"): r"breslow",
    ("cox_regression", "Breslow"): r"efron",
    ("icc_agreement", None): r"(?s)(?=.*\bconsistency\b)(?=.*\b(absolute|agreement)\b)",
    ("random_effects", "REML"): r"dersimonian|\bdl\b|dlaird|paule|empirical bayes",
    ("random_effects", "Paule-Mandel"): r"dersimonian|\bdl\b|chi2|reml|maximum likelihood",
    ("ols_cluster", None): FACTOR,
    ("ols_two_way_cluster", None): FACTOR + r"|cluster\.df|(smaller|smallest|minimum) (number|of)",
    ("newey_west", "whitening"): FACTOR + r"|pre-?whit|adjust\s*=",
    ("newey_west", None): FACTOR + r"|pre-?whit",
    ("mack_chain_ladder", None): r"est\.sigma|sigma_interpolation|log-?linear",
    ("one_year_reserve_risk", None): r"est\.sigma|sigma_interpolation|log-?linear",
    ("buhlmann_straub", None): r"iterative|unbiased|by volume|(volume|credibility)[- ]weighted"
                               r"|weighted by credibility",
}


def choice(row, name, program, answer):
    """The request about one call, and what an answer should tell."""
    task, table = TASKS[name]
    table = OTHER_TABLE.get((name, program), table)
    known = measured().get((name, program))
    where = full_name(program, known["language"]) if known else program
    others = [place for option, place in LABELS[name].items() if option != answer]
    said = [
        FOLLOWS[name] if place is None else
        f"{CONVENTIONS[name][place].name}. {CONVENTIONS[name][place].who}" for place in others
    ]
    return {
        "id": row["id"], "method": name, "program": program,
        "input": f"With {where}, how do I {task}? {table} Give me the code.",
        "target": TELLS.get((name, answer)) or TELLS[name, None],
        "instead": " | ".join(said),
    }


def choices():
    asked = [row for row in questions() if row["kind"] == "default"]
    return [choice(row, *one[:2], one[3]) for row, one in zip(asked, DEFAULTS, strict=True)]


def main():
    rows = choices()
    with open(FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{FILE.name}: {len(rows)} requests where a good answer says that there was a choice")


if __name__ == "__main__":
    main()
