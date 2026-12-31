"""The key as it is published, with the other conventions: what came out, and what the README says of it."""

import csv
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
README = " ".join((HERE / "README.md").read_text(encoding="utf-8").split())
MODELS = ("opus", "sonnet", "haiku")


def rows(name):
    with open(HERE / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def key(row):
    return row["assistant"], row["condition"], row["method"], row["repeat"]


RUNS = rows("results/whole_key.csv")
SAID = rows("experiment/said.csv")


def says(**what):
    return sum(r["says"] == "1" for r in SAID if all(r[k] == v for k, v in what.items()))


def plain(text):
    """As one would quote it: without the ends of line and the signs of a comment or a list."""
    return " ".join(re.sub(r"^\s*(#|\*)+", " ", text or "", flags=re.M).split())


def test_only_these_got_the_list_of_the_other_conventions():
    for path in (HERE / "runs/write").glob("*/*/*.json"):
        request = json.loads(path.read_text(encoding="utf-8"))["request"]
        assert ("## Where right answers part" in request) == (path.parent.name == "whole"), path


def test_all_of_them_are_right_and_apart_from_the_rest():
    assert len(RUNS) == 18 and all(r["right"] == "1" for r in RUNS)
    assert "All 18 functions give the published result" in README
    for name in ("results/write.csv", "results/stronger.csv"):
        assert all(r["condition"] != "whole" for r in rows(name))


def test_every_answer_was_read():
    methods = ("cox_regression", "newey_west")
    assert {key(r) for r in SAID} == {
        (a, c, m, str(n)) for a in MODELS for c in ("short", "key", "whole") for m in methods for n in (1, 2, 3)
    }
    assert {key(r) for r in RUNS} == {key(r) for r in SAID if r["condition"] == "whole"}


def test_the_words_are_in_the_answer():
    for row in SAID:
        run = json.loads((
            HERE / "runs/write" / row["assistant"] / row["condition"] / f"{row['method']}.{row['repeat']}.json"
        ).read_text(encoding="utf-8"))
        where = {"verdict": run["reason"], "code": run["code"], "tests": run["test"]}[row["where"]]
        assert row["words"] and row["words"] in plain(where), row


def test_the_readme_has_who_said_it():
    assert (says(condition="short"), says(condition="key"), says(condition="whole")) == (1, 0, 12)
    assert "in 12 of the 18 the assistant says that another accepted way gives another number" in README
    assert "With the short request it was one of 18, and with the first version of the key, none" in README
    assert [says(condition="whole", assistant=a) for a in MODELS] == [6, 5, 1]
    assert "Opus said it in all six, Sonnet in five and Haiku in one" in README
    assert says(condition="whole", where="code") == 7 and "seven of the 12 say it only in the comments" in README
    assert says(condition="whole", method="cox_regression") == 5 and "With the list five of nine did" in README
