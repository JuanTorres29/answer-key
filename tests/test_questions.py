"""The answers of keys/questions.csv come out of the functions and of the packages that we ran."""

import csv

import numpy as np
import pytest

from bank.check import load
from bank.conventions import CONVENTIONS
from bank.entries import ENTRIES
from bank.options import DEFAULTS, LABELS, measured
from bank.questions import COLUMNS, FILE, NUMBERS, _values, number, questions
from experiment.ask import is_right


def test_file_is_up_to_date():
    with open(FILE, encoding="utf-8", newline="") as file:
        assert list(csv.DictReader(file)) == [
            {column: str(row[column]) for column in COLUMNS} for row in questions()
        ]


@pytest.mark.parametrize("one", NUMBERS, ids=lambda one: f"{one[0]}-{one[2]}")
def test_number_is_what_the_method_gives(one):
    name, which, output, place, decimals, _ = one
    values = _values(load(name), ENTRIES[name].examples[which], output)
    assert number(*one)["target"] == f"ANSWER: {values[place]:.{decimals}f}"


@pytest.mark.parametrize("one", DEFAULTS, ids=lambda one: f"{one[0]}-{one[1]}")
def test_default_is_what_the_package_gave(one):
    """The convention of the answer gives the number that came out of the package."""
    name, program, _, answer, *source = one
    place = LABELS[name][answer]
    if source:
        assert (name, program) not in measured()
        return
    row = measured()[name, program]
    assert (row["agrees"] == "1") == (place is None)
    if place is None:
        return
    example = next(e for e in ENTRIES[name].examples if e.name == row.get("example", e.name))
    if name == "mack_chain_ladder":
        example = ENTRIES[name].examples[CONVENTIONS[name][place].example]
    output = row["output"] if row["output"] in example.published else f"`{row['output']}`"
    if output not in example.published:
        output = row["output"].strip("`")
    values = _values(CONVENTIONS[name][place].function, example, output)
    assert np.any(np.isclose(values, float(row["default_gives"]), rtol=1e-5))


# what to add to get the number of a colleague, written by hand and not out of the tables
MATCHED = [
    "cox_regression: SAS, survival: `ties = \"breslow\"`",
    "cox_regression: survival, SAS: `TIES=EFRON`",
    "cox_regression: survival exact, SAS: `TIES=DISCRETE`",
    "cox_regression: SAS exact, survival: no option",
    "cox_regression: survival exact, Stata: `exactp`",
    "cox_regression: SAS exact, Stata: `exactm`",
    "cox_regression: Stata, lifelines: no option",
    "cox_regression: survival, statsmodels: `ties=\"efron\"`",
    "cox_regression: Stata, scikit-survival: nothing",
    "icc_agreement: SPSS, irr: `model = \"twoway\", type = \"consistency\"`",
    "icc_agreement: Stata, irr: `model = \"twoway\", type = \"agreement\"`",
    "icc_agreement: irr, SPSS: `/ICC=MODEL(ONEWAY)`",
    "icc_agreement: SPSS, Stata: `consistency`",
    "icc_agreement: irr, Stata: `icc score subject`",
    "random_effects: statsmodels, metafor: `method = \"PM\"`",
    "random_effects: metafor, statsmodels: no option",
    "random_effects: Stata, metafor: nothing",
    "random_effects: statsmodels, Stata: `random(ebayes)`",
    "random_effects: metafor DL, statsmodels: `method_re=\"dl\"`",
    "ols_cluster: fixest, linearmodels: `debiased=True`",
    "ols_cluster: statsmodels, sandwich: nothing",
    "ols_two_way_cluster: sandwich, fixest: `ssc = ssc(G.df = \"conventional\")`",
    "ols_two_way_cluster: fixest, pyfixest: nothing",
    "newey_west: Stata, sandwich: `prewhite = FALSE, adjust = TRUE`",
    "newey_west: statsmodels, sandwich: `prewhite = FALSE`",
    "newey_west: Stata, statsmodels: `cov_kwds={\"maxlags\": 3, \"use_correction\": True}`",
    "newey_west: Stata, linearmodels: `debiased=True`",
    "mack_chain_ladder: ChainLadder, chainladder: nothing",
    "mack_chain_ladder: ChainLadder Mack, chainladder: `sigma_interpolation=\"mack\"`",
]


def test_match_is_what_the_manuals_and_the_packages_say():
    asked = [row for row in questions() if row["kind"] == "match"]
    assert len(asked) == len(MATCHED)
    for row, expected in zip(asked, MATCHED):
        method, _, answer = expected.split(": ", 2)
        letter = row["target"].removeprefix("ANSWER: ")
        line = next(x for x in row["input"].splitlines() if x.startswith(f"{letter}) "))
        assert row["method"] == method
        assert line[3:].startswith({"no option": "it has no option"}.get(answer, answer)), expected


@pytest.mark.parametrize("reply, target, right", [
    ("It is Efron.\n\nANSWER: Efron", "ANSWER: Efron", True),
    ("**ANSWER:** `B`", "ANSWER: B", True),
    ("ANSWER: B) `exactm`", "ANSWER: B", True),
    ("ANSWER: A\nNo, wait.\nANSWER: C", "ANSWER: A", False),
    ("ANSWER: none", "ANSWER: no", False),
    ("ANSWER: one way", "ANSWER: one for each", False),
    ("I would say B", "ANSWER: B", False),
])
def test_what_counts_as_right(reply, target, right):
    assert is_right(reply, target) == right
