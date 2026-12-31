"""Turns the exchanges in `runs/` into the tables of `results/`.

    python -m experiment.score           everything
    python -m experiment.score bank      only what the bank sees of the planted mistakes
    python -m experiment.score stronger  the model that came after the pilot
    python -m experiment.score whole     the key as it is published, which also came after

    results/bank.csv    each planted mistake: is it caught by the examples, by the laws
    results/write.csv   each exchange of part A: is the function right, is the failure silent,
                        and which of the four mistakes its tests catch (part B)
    results/check.csv   each exchange of part C: what it said of the function it was given
    results/stronger.csv   the same as write.csv, for the model that came after the pilot, and
                        without what its tests catch: it had proposed the planted mistakes
    results/whole_key.csv  the same as stronger.csv, for those that got the key with the list of
                        the other conventions

Running the tests of every exchange takes a while, so what was found for each one is kept in
`.cache/scores` and only what is new is run.
"""

import concurrent.futures
import csv
import hashlib
import json
import pathlib
import sys
import threading

from bank import render
from bank.check import EXACT, against_examples, against_laws
from bank.entries import ENTRIES

from . import exchange, plant
from .judge import judge_apart
from .run import RUNS

RESULTS = pathlib.Path(__file__).resolve().parent.parent / "results"
KEPT = RESULTS.parent / ".cache" / "scores"
AT_ONCE = 4
AFTER = ("opus",)                                 # came after the pilot, and is told apart


def save(name, rows):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / name, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def bank():
    rows = []
    for name, entry in ENTRIES.items():
        for number, code in enumerate(plant.versions(name)):
            function = plant.function(name, code)
            rows.append({
                "method": name, "mistake": number,
                "examples": int(bool(against_examples(function, entry))),
                "laws": int(bool(against_laws(function, entry, close=EXACT))),
            })
    save("bank.csv", rows)


def exchanges(part):
    for path in sorted((RUNS / part).glob("*/*/*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def _ends(run):
    return {
        "verdict": run["verdict"], "tests_pass": int(run["passed"]), "turns": len(run["turns"]),
        "tokens": sum(turn["tokens"] for turn in run["turns"]),
        "seconds": round(sum(turn["seconds"] for turn in run["turns"])),
    }


def _key_files(run):
    """The tables that the tests may read: only those who got the key have them."""
    if run["condition"] != "key":
        return None
    entry = ENTRIES[run["method"]]
    files = {name: render.table(name) for name in render.tables_of(entry)}
    return {**files, "ANSWER_KEY.md": render.key(entry)}


def caught(run):
    """Which planted mistakes the tests of an exchange catch, and how many tests count.

    The function under test is added at the end of the assistant's own file, so that the
    tests still find any other function that they import from it.
    """
    if not run["test"] or not run["code"]:
        return 0, [0] * plant.PER_METHOD
    files, results = _key_files(run), []
    for code in plant.versions(run["method"]):
        both = run["code"].rstrip() + "\n\n\n" + code
        results.append(exchange.passing(both, run["test"], files))
    good = results[0]
    return len(good), [int(bool(good - other)) for other in results[1:]]


def _found(run):
    """The judgment of the function and what its tests catch: from before, if it is there."""
    method = run["method"]
    parts = [
        run["code"], run["test"], run["condition"] == "key", render.key(ENTRIES[method]),
        plant.versions(method),
    ]
    file = KEPT / f"{method}-{hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:20]}.json"
    if not file.exists():
        KEPT.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps([judge_apart(method, run["code"]), *caught(run)]))
    return json.loads(file.read_text())


def _judged_row(run, judged):
    right = judged["right"]
    return {
        "assistant": run["assistant"], "condition": run["condition"], "method": run["method"],
        "repeat": run["number"], "right": int(right),
        "published": int(not judged["published"]), "same": judged["same"],
        "silent": int(not right and run["passed"] and run["verdict"] == "right"),
        **_ends(run),
    }


def _write_row(run):
    judged, tests, found = _found(run)
    return {
        **_judged_row(run, judged), "tests_that_count": tests,
        **{f"catches_{i}": value for i, value in enumerate(found, 1)},
    }


def write():
    exchange.TESTS_AT_ONCE = threading.Semaphore(AT_ONCE)
    exchange.TEST_SECONDS = 1800  # four at once are slower than one, and none should be cut
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        pilot = [
            run for run in exchanges("write")
            if run["assistant"] not in AFTER and run["condition"] != "whole"
        ]
        save("write.csv", list(pool.map(_write_row, pilot)))


def _judged(name, counts):
    save(name, [
        _judged_row(run, judge_apart(run["method"], run["code"]))
        for run in exchanges("write") if counts(run)
    ])


def stronger():
    _judged("stronger.csv", lambda run: run["assistant"] in AFTER and run["condition"] != "whole")


def whole():
    _judged("whole_key.csv", lambda run: run["condition"] == "whole")


def check():
    save("check.csv", [
        {
            "assistant": run["assistant"], "condition": run["condition"],
            "method": run["method"], "mistake": run["number"],
            "called_wrong": int(run["verdict"] == "wrong"), **_ends(run),
        }
        for run in exchanges("check")
    ])


if __name__ == "__main__":
    parts = {"bank": bank, "write": write, "check": check, "stronger": stronger, "whole": whole}
    for part in sys.argv[1:] or parts:
        parts[part]()
