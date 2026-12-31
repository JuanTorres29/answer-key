"""What the README says of the papers redone by assistants, from the pairs in `results/redone_pairs.csv`."""

import csv
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOLDER = ROOT / "experiment" / "redone"


def module(name):
    spec = importlib.util.spec_from_file_location(name, FOLDER / f"{name}.py")
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


one_factor, explain = module("one_factor"), module("explain")
GOOD = one_factor.with_the_coefficient(one_factor.read(ROOT / "results/redone_pairs.csv"))
CASES = list(explain.explained(GOOD))
SAID = re.sub(r"\s+", " ", (FOLDER / "README.md").read_text(encoding="utf-8"))
FRONT = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8"))


def rows(name):
    with open(ROOT / "results" / name, encoding="utf-8", newline="") as lines:
        return list(csv.DictReader(lines))


def test_the_count_of_each_system():
    saved = rows("redone_systems.csv")
    again = list(one_factor.by_system(GOOD, GOOD))
    assert [(s, str(kept), str(wrong)) for s, _, kept, wrong in again] == [
        (r["system"], r["right_coefficient"], r["wrong_standard_error"]) for r in saved]
    for _, _, kept, wrong in again:
        assert f"| {kept:,} | {wrong} ({wrong / kept:.0%}) |" in SAID


def test_the_columns():
    columns, wrong, tested, passed = one_factor.test(GOOD)
    alone, papers = len(wrong) - len(tested), len({key[0] for key in passed})
    assert (len(columns), len(wrong), alone) == (1244, 402, 197)
    assert f"Of the {len(wrong)} columns with a wrong standard error, {alone} have a single" in SAID
    assert f"In {len(passed)} of the other {len(tested)}, in {papers} papers, one factor fits" in SAID


def test_the_cases():
    assert [{k: str(v) for k, v in case.items()} for case in CASES] == rows("redone.csv")
    for case in CASES:
        assert case["right_with_the_factor"] == case["standard_errors"]
        if case["kind"] == "convention":
            numbers = [case[n] for n in ("standard_errors", "right_as_they_came", "right_with_the_factor")]
            assert f"| {float(case['factor']):.3f} | " + " | ".join(map(str, numbers)) + " |" in SAID
        if case["groups_that_fit"]:
            low, high = case["groups_that_fit"].split(" to ")
            assert f"{int(low):,} to {int(high):,} " in SAID


def test_what_the_front_page_says():
    known = [case for case in CASES if case["kind"] == "convention"]
    changed = sum(c["right_with_the_factor"] - c["right_as_they_came"] for c in known)
    wrong = sum(not r["ok"] for r in GOOD)
    assert f"At least {changed} of those {wrong} follow another convention" in FRONT
    assert f"There are {len(GOOD):,} of them" in FRONT
    kinds = {"fixed effects": [], "logit": [], "deviation": []}
    for case in known:
        kinds[next(k for k in kinds if k in case["in_the_paper"])].append(case)
    for some in kinds.values():
        numbers = [sum(c[n] for c in some)
                   for n in ("standard_errors", "right_as_they_came", "right_with_the_factor")]
        assert "| " + " | ".join(map(str, numbers)) + " |" in FRONT


def test_a_star_moves():
    """0.134 (0.050) and -0.016 (0.006), with the errors of GPT-5.4: the first two are below 0.01."""
    for b, printed, redone in ((0.134, 0.050, 0.0567), (0.016, 0.006, 0.0068)):
        assert any(abs(r["printed"]) == b and r["printed_se"] == printed and f"{r['redone_se']:.4f}" == str(redone)
                   and r["system"] == "gpt-5.4 codex" for r in GOOD)
        assert b / printed > 2.576 > b / redone > 1.960
