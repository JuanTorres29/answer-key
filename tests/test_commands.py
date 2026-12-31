"""The two tables of Stata: what each reply says is in the reply, and the README counts it right."""

import csv
import json
import pathlib

from experiment.ask import given
from experiment.commands import CONDITIONS, QUESTION, READ, RESULTS, RIGHT, request

HERE = pathlib.Path(__file__).resolve().parent.parent
README = " ".join((HERE / "README.md").read_text(encoding="utf-8").split())
MODELS = ("opus", "sonnet", "haiku")


def rows(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


SAID = rows(RESULTS)


def reply(row):
    path = HERE / "runs/commands" / row["assistant"] / row["condition"] / f"{row['repeat']}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_every_reply_was_read():
    assert {(r["assistant"], r["condition"], r["repeat"]) for r in SAID} == {
        (a, c, n) for a in MODELS for c in CONDITIONS for n in "123"
    }
    assert [{k: r[k] for k in r if k != "right"} for r in SAID] == rows(READ)


def test_the_words_are_in_the_reply():
    for row in SAID:
        kept = reply(row)
        assert row["words"] in " ".join(kept["reply"].split()), row
        assert kept["input"].startswith(QUESTION)
        asks = any(f'{name} = "conventional"' in kept["reply"] for name in ("G.df", "cluster.df"))
        assert asks or row["regress"] == "default"
        assert row["right"] == str(int(all(row[command] == way for command, way in RIGHT.items())))


def test_with_the_key_the_question_carries_it():
    for row in SAID:
        assert ("### What to write in each program" in reply(row)["input"]) == (row["condition"] == "skill")
    assert QUESTION in given(request(1), "alone")


def test_the_readme_counts_them():
    for name, condition in (("The question alone", "alone"),
                            ("The question and the key, as a skill", "skill")):
        kept = [r for r in SAID if r["condition"] == condition]
        right, one = (sum(r[column] == "1" for r in kept) for column in ("right", "one_variable"))
        assert f"| {name} | {right} of {len(kept)} | {one} of {len(kept)} |" in README
