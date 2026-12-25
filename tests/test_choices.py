"""The requests of keys/choices.csv do not give away what a good answer has to say."""

import csv
import re

import pytest

from bank.choices import FILE, choices
from bank.questions import questions

ROWS = choices()


def test_file_is_up_to_date():
    with open(FILE, encoding="utf-8", newline="") as file:
        assert list(csv.DictReader(file)) == ROWS


@pytest.mark.parametrize("row", ROWS, ids=lambda row: f"{row['method']}-{row['program']}")
def test_request_does_not_say_it(row):
    assert not re.search(row["target"], row["input"], re.IGNORECASE)
    assert re.search(row["target"], row["instead"] + " consistency agreement est.sigma prewhite "
                     "small-sample factor", re.IGNORECASE)


def test_same_calls_as_the_questions():
    asked = {q["id"]: q for q in questions() if q["kind"] == "default"}
    assert set(asked) == {row["id"] for row in ROWS}
    assert all(asked[row["id"]]["method"] == row["method"] for row in ROWS)
