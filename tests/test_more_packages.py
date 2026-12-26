"""What the README says about the other packages is what the table has, and how the table compares."""

import pathlib

import numpy as np

from experiment.more_packages.table import (
    GIVES, NEAR, NOTES, OTHER, RIGHT, WARNS, WRONG, count, gap, shorter,
)

README = pathlib.Path(__file__).resolve().parent.parent / "README.md"


def test_readme_says_what_the_table_has():
    c, text = count(), " ".join(README.read_text(encoding="utf-8").split())
    of, gives = c["languages"], c["gives"]
    assert f"I called {sum(of.values())} more, and most of" in text
    assert (
        f"{of['Python']} of Python, {of['R']} of R, {of['JavaScript']} of JavaScript and {of['Julia']} of Julia"
        in text
    )
    assert f"| The published number | {gives[RIGHT] + gives[NEAR]} |" in text
    assert f"the number of another accepted way | {gives[OTHER]} |" in text
    assert f"breaks the ties at random | {gives[WARNS]} |" in text
    assert f"a wrong number | {gives[WRONG]} |" in text
    assert sum(gives.values()) == gives[RIGHT] + gives[NEAR] + gives[OTHER] + gives[WARNS] + gives[WRONG]


def test_every_wrong_one_is_in_the_readme_with_its_report():
    section = README.read_text(encoding="utf-8").split("### And in the packages that one installs?")[1]
    section = section.split("## One data set, four answers")[0]
    for row in count()["rows"]:
        if row["gives"] == WRONG:
            assert row["package"] in section
            if "https://" in row["note"]:
                assert row["note"].split()[-1] in section
    assert all(kind in GIVES for kind, _ in NOTES.values())


def test_how_far_a_package_is():
    right = {"time": np.array([1.0, 2.0]), "survival": np.array([0.5, 0.0]), "std_err": np.array([0.2, np.nan])}
    assert gap({"time": [1, 2], "survival": [0.5, 0], "std_err": [0.2, 0]}, right) == 0
    assert gap({"time": [0, 1, 1.5, 2], "survival": [1, 0.5, 0.5, 0]}, right) == 0
    assert np.isclose(gap({"time": [1, 2], "survival": [0.55, 0]}, right), 0.1)
    assert gap({"time": [1, 2], "survival": [0.5, None]}, right) == np.inf
    assert gap({"failed": "it stopped"}, right) == np.inf


def test_fewer_decimals():
    right = {"statistic": 0.0302384, "p_value": 0.8619503}
    assert shorter({"statistic": [0.0302], "p_value": [0.8619503]}, right)
    assert not shorter({"statistic": [0.0303], "p_value": [0.8619503]}, right)
