"""What each package gives, next to what the key gives on the same data: results/more_packages.csv.

    python -m experiment.more_packages.table inputs.json outputs.jsonl    writes the table
    python -m experiment.more_packages.table                              counts it

`off_by` is how far a package is from the number of the key, relative to that number, in the worst of its
outputs and data sets. A 1 is as much as the number itself, or more.
"""

import collections
import csv
import json
import pathlib
import sys

import numpy as np

from bank.check import call, load
from bank.conventions import CONVENTIONS, _icc_consistency, _icc_one_way, _mean_squares

FILE = pathlib.Path(__file__).resolve().parent.parent.parent / "results" / "more_packages.csv"
COLUMNS = ["language", "package", "version", "method", "outputs", "data_sets", "gives", "off_by", "note"]
CLOSE, ROUNDED = 2e-4, 2e-3               # how far from the number of the key, relative to it
RIGHT, NEAR, OTHER, WARNS, WRONG, UNREAD = GIVES = (
    "the published number", "the published number, to fewer digits", "another accepted way",
    "another number, and it says so", "a wrong number", "another number, and I have not read why",
)

# ----- what no convention explains. Each one was read, and those that are wrong have been reported.

GITHUB = "https://github.com/"
ONE_LINE = "The F of the raters, or the ICC(2,1) that needs it, divides once more by the subjects. "
NOTES = {
    ("mets", "cox_regression"): (WRONG, "When several events share a time, the coefficient depends "
                                 f"on the order of the rows. {GITHUB}kkholst/mets/issues/24"),
    ("mets", "kaplan_meier"): (
        WRONG, "At a time with several events, it gives the curve after the first of them. It was "
        "reported in October and corrected, but not yet in the version that one installs. "
        f"{GITHUB}kkholst/mets/issues/23"),
    ("nipype", "icc_agreement"): (WRONG, f"{ONE_LINE}{GITHUB}nipy/nipype/pull/3852"),
    ("nltools", "icc_agreement"): (WRONG, f"{ONE_LINE}{GITHUB}cosanlab/nltools/issues/567"),
    ("rapidtide", "icc_agreement"): (WRONG, f"{ONE_LINE}{GITHUB}bbfrederick/rapidtide/issues/364"),
    ("WORC", "icc_agreement"): (WRONG, f"{ONE_LINE}{GITHUB}MStarmans91/WORC/issues/101"),
    ("@statlab/core", "icc_agreement"): (WRONG, "What it calls ICC(1,1) is ICC(3,1). "
                                         f"{GITHUB}mpdecker/statlab/issues/10"),
    ("@fullstax/kaplan-meier-estimator", "kaplan_meier"): (
        WRONG, "The curve is another one if the times do not come in order. "
        f"{GITHUB}fllstx/kaplan-meier-estimator/issues/5"),
    ("survivalpredict", "cox_regression"): (
        WRONG, "With Efron's way, the coefficient depends on the order of the rows. Somebody had "
        f"already sent the correction. {GITHUB}pr38/survivalpredict/pull/4"),
    ("multiwayvcov", "ols_two_way_cluster"): (
        WRONG, "It names each pair of groups by joining the two numbers with nothing between them, so 1 "
        "with 12 and 11 with 2 are the same pair. And if every pair exists, it takes each row as a pair of "
        "its own, even when a pair has several. Its author knows it by email."),
    ("timereg", "cox_regression"): (WARNS, "It breaks ties at random, and prints a warning."),
}


def right_ones(method, given):
    """What the key gives. For agreement, also three numbers that some packages give next to it."""
    ours = call(load(method), given)
    if method == "icc_agreement":
        ratings = np.asarray(given[0], float)
        _, _, _, error = _mean_squares(ratings)
        ours |= {
            "one_way": _icc_one_way(ratings)["single"],
            "consistency": _icc_consistency(ratings)["single"],
            "f_raters": len(ratings) * np.var(ratings.mean(axis=0), ddof=1) / error,
        }
    return ours


def step(got, at):
    """The values of a curve at some times, where the package may give it at others."""
    time = np.array(got["time"], float)
    places = [np.flatnonzero(time <= t)[-1] if (time <= t).any() else -1 for t in at]
    return {
        name: [values[i] if i >= 0 else np.nan for i in places]
        for name, values in got.items() if name != "time"
    }


def side_by_side(got, right):
    """The numbers of a package next to those of the key, for each output of the package.

    Where a curve ends in zero, the key has no error and some packages give a zero: that isn't compared.
    """
    if "time" in got:
        got = step(got, np.ravel(right["time"]))
    for name, values in got.items():
        mine, theirs = np.array(values, float).ravel(), np.ravel(np.asarray(right[name], float))
        if len(mine) != len(theirs):
            mine = np.full(len(theirs), np.nan)
        there = ~np.isnan(theirs)
        yield name, mine[there], theirs[there]


def gap(got, right):
    """How far a package is from some numbers, in the worst of its outputs."""
    if "failed" in got:
        return np.inf
    far = 0.0
    for name, mine, theirs in side_by_side(got, right):
        apart, size = np.abs(mine - theirs), np.abs(theirs)
        if name == "coef" and "std_err" in right:           # a coefficient can be almost zero
            size = np.maximum(size, right["std_err"])
        apart = np.where(apart < 1e-6, 0, apart / np.maximum(size, 1e-12))
        far = max(far, float(np.max(np.nan_to_num(apart, nan=np.inf), initial=0)))
    return far


def shorter(got, right):
    """If a package only differs in that it gives fewer decimals, and three at least."""
    return "failed" not in got and all(
        any(
            np.allclose(mine, near, rtol=CLOSE, atol=1e-6)
            for near in (theirs, *(np.round(theirs, places) for places in range(3, 6)))
        )
        for _, mine, theirs in side_by_side(got, right)
    )


def follows(row, sets):
    """What a package gives, how far that is from the key, and why if it isn't its number."""
    method, out = row["method"], row["out"]
    ours = [right_ones(method, given) for given in sets]
    far = max(gap(got, right) for got, right in zip(out, ours, strict=True))
    if far <= CLOSE:
        return RIGHT, far, ""
    for other in CONVENTIONS[method]:
        if all(                                             # it stops at the first that differs
            gap(got, {**right, **call(other.function, given)}) <= CLOSE
            for got, right, given in zip(out, ours, sets)
        ):
            return OTHER, far, other.name
    if far <= ROUNDED or all(map(shorter, out, ours)):
        return NEAR, far, ""
    return UNREAD, far, next((got["failed"] for got in out if "failed" in got), "")


def make(inputs, outputs):
    inputs = json.loads(pathlib.Path(inputs).read_text(encoding="utf-8"))
    lines = pathlib.Path(outputs).read_text(encoding="utf-8").splitlines()
    rows, left = [], dict(NOTES)
    for row in map(json.loads, lines):
        sets = [[
            np.array(value, float) if name == "triangle" else value
            for name, value in given.items()
        ] for given in inputs[row["method"]]]
        gives, far, note = follows(row, sets)
        if known := left.pop((row["package"], row["method"]), None):
            if gives != UNREAD:
                print(f"{row['package']}, {row['method']}: it has a note, and it gives {gives}")
            gives, note = known
        elif gives == UNREAD:
            print(f"{row['package']} {row['version']}, {row['method']}: {gives}, off by {far:.2g}. {note}")
        rows.append({
            **{name: row[name] for name in ("language", "package", "version", "method")},
            "outputs": " ".join(sorted({
                name for got in row["out"] for name in got if name not in ("time", "failed")})),
            "data_sets": len(row["out"]), "gives": gives, "off_by": f"{min(far, 1):.1g}", "note": note,
        })
    for package, method in left:
        print(f"{package}, {method}: it has a note, and nothing came out")
    rows.sort(key=lambda row: (row["language"], row["package"].lower(), row["method"]))
    with open(FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def count():
    """The packages of each language, and the worst that each one gives."""
    with open(FILE, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    worst = {}
    for row in rows:
        package = row["language"], row["package"]
        worst[package] = max(worst.get(package, 0), GIVES.index(row["gives"]))
    return {
        "rows": rows,
        "languages": collections.Counter(language for language, _ in worst),
        "gives": collections.Counter(GIVES[place] for place in worst.values()),
    }


if __name__ == "__main__":
    if sys.argv[1:]:
        make(*sys.argv[1:])
    counted = count()
    print(f"{sum(counted['languages'].values())} packages, {len(counted['rows'])} calls")
    for what in ("languages", "gives"):
        print("; ".join(f"{name}: {n}" for name, n in counted[what].items()))
