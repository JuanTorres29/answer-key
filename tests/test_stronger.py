"""The model that came after the pilot: every miss was read, and the README says what the table says."""

import csv
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
README = " ".join((HERE / "README.md").read_text(encoding="utf-8").split())


def rows(name):
    with open(HERE / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def key(row):
    return row["assistant"], row["condition"], row["method"], row["repeat"]


RUNS = rows("results/stronger.csv")
READ = {key(r): r for r in rows("experiment/reading.csv") if r["assistant"] == "opus"}
MISSED = [r for r in RUNS if r["right"] == "0"]


def test_every_miss_was_read_and_nothing_else():
    assert {key(r) for r in MISSED} == set(READ)


def test_it_is_apart_from_the_pilot():
    assert all(r["assistant"] != "opus" for r in rows("results/write.csv"))
    assert not any(name.startswith("catches") for name in RUNS[0])


def test_the_readme_has_its_numbers():
    short = [r for r in RUNS if r["condition"] == "short"]
    right = lambda table, who: sum(int(r["right"]) for r in table if r["assistant"] == who and r["condition"] == "short")
    pilot = rows("results/write.csv")
    assert len(short) == 48 and len(MISSED) == 6
    assert (f"Of its 48 functions, {right(RUNS, 'opus')} give the published result, "
            f"next to {right(pilot, 'haiku')} of Haiku and {right(pilot, 'sonnet')} of Sonnet") in README
    assert {r["kind"] for r in READ.values()} == {"convention"}
    assert sorted(r["method"] for r in MISSED) == ["cox_regression"] * 3 + ["newey_west"] * 3
    assert [r["said"] for r in READ.values()].count("warns") == 1 and "only one says that R gives another number" in README
    assert sum(int(r["silent"]) for r in MISSED) == 2 and "two were called right" in README


def test_with_the_key_they_are_right():
    again = [r for r in RUNS if r["condition"] == "key"]
    assert len(again) == 6 and {r["method"] for r in again} == {r["method"] for r in MISSED}
    assert all(r["right"] == "1" for r in again)
