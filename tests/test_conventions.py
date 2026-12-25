"""The other conventions give what someone else printed, or what a package gives."""

import csv
import pathlib

import numpy as np
import pytest

from bank.check import call, convention_of, printed
from bank.conventions import CONVENTIONS, FOLLOWS
from bank.entries import ENTRIES

RESULTS = pathlib.Path(__file__).resolve().parent.parent / "results"

# method, which of its conventions, output, the number as printed
PRINTED = [
    # G. Rodriguez, https://grodri.github.io/survival/cox
    ("cox_regression", 0, "coef", "-1.5091914"),
    ("cox_regression", 1, "coef", "-1.628244"),
    ("cox_regression", 2, "coef", "-1.5981915"),
    # D. Howell, https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html
    ("icc_agreement", 0, "single", "0.71"),
    ("icc_agreement", 0, "average", "0.91"),
    ("icc_agreement", 1, "single", "0.17"),
    ("icc_agreement", 1, "average", "0.44"),
]


def gives(method, convention):
    example = ENTRIES[method].examples[convention.example]
    return call(convention.function, example.arguments())


def test_every_method_says_what_it_follows():
    assert set(FOLLOWS) == set(CONVENTIONS) == set(ENTRIES)


@pytest.mark.parametrize("method, which, output, text", PRINTED)
def test_against_what_is_printed(method, which, output, text):
    value = np.ravel(gives(method, CONVENTIONS[method][which])[output])[0]
    number, slack = printed(text)
    assert abs(value - number) <= slack


def packages_that_differ():
    rows = []
    for name in ("packages.csv", "packages_r.csv"):
        with open(RESULTS / name, encoding="utf-8") as file:
            rows += [row for row in csv.DictReader(file) if row["agrees"] == "0"]
    return rows


@pytest.mark.parametrize(
    "row", packages_that_differ(), ids=lambda row: f"{row['method']}-{row['package']}"
)
def test_a_package_that_differs_follows_one_of_them(row):
    """Each default that differs, as bank/packages.py and r/packages.R measured it, is explained."""
    output, found = row["output"].strip("`"), float(row["default_gives"])
    values = [
        value for convention in CONVENTIONS[row["method"]]
        for value in np.ravel(gives(row["method"], convention).get(output, []))
    ]
    assert np.any(np.isclose(values, found, rtol=5e-5))


@pytest.mark.parametrize("method", ENTRIES)
def test_each_one_is_told_from_the_others(method):
    """A function that follows a convention is recognised, and no two are the same."""
    for convention in CONVENTIONS[method]:
        assert convention_of(convention.function, method, ENTRIES[method]) is convention
