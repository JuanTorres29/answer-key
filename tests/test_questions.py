"""The answers of keys/questions.csv come out of the functions and of the packages that we ran."""

import csv

import numpy as np
import pytest

from bank.check import load
from bank.conventions import CONVENTIONS
from bank.entries import ENTRIES
from bank.questions import (
    CHOICES, COLUMNS, DEFAULTS, FILE, NUMBERS, _values, measured, number, questions,
)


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
    place = CHOICES[name][1][answer]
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
