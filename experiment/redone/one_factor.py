"""How many wrong standard errors differ from the printed one by one factor.

    python -I experiment/redone/one_factor.py pairs.csv results

What is counted and why is in PLAN.md. It leaves two tables in that folder:
`redone_systems.csv`, the count of each system, and `redone_pairs.csv`, the
pairs with the right coefficient. With the second one it can be run again
without the original file.
"""

import csv
import pathlib
import random
import sys
from collections import defaultdict

TIMES = 1000
SEED = 20261231


def right(new, printed, digits):
    """Rounded to the digits printed, it is the printed one."""
    return abs(new - printed) <= 0.5 * 10 ** -digits * (1 + 1e-9)


def rounding(new):
    """Half a unit of the last digit, if the system wrote few digits."""
    decimals = len(repr(new).partition(".")[2]) if "e" not in repr(new) else 99
    return 0.5 * 10 ** -decimals if decimals < 6 else 0.0


def factor(printed, digits, new):
    """The new standard error over the printed one, both as they were rounded."""
    half, other = 0.5 * 10 ** -digits, rounding(new)
    low = (new - other) / (printed + half)
    return low, ((new + other) / (printed - half) if printed > half else float("inf"))


def same(ranges):
    """The numbers that fit in every range, if there are any."""
    low, high = max(r[0] for r in ranges), min(r[1] for r in ranges)
    return (low, high) if low <= high * (1 + 1e-9) else None


def one_factor(ranges):
    """One number fits in all, and 1 does not."""
    fits = same(ranges)
    return bool(fits) and not fits[0] <= 1 <= fits[1]


def read(path):
    with open(path, encoding="utf-8", newline="") as lines:
        for r in csv.DictReader(lines):
            for name in ("printed", "redone", "printed_se", "redone_se"):
                r[name] = float(r[name])
            r["digits"], r["se_digits"] = int(r["digits"]), int(r["se_digits"])
            if r["printed_se"] > 0 and r["redone_se"] > 0:
                yield r


def with_the_coefficient(pairs):
    """The pairs whose coefficient is right, and whether the error is."""
    good = [r for r in pairs if right(r["redone"], r["printed"], r["digits"])]
    for r in good:
        r["ok"] = right(r["redone_se"], r["printed_se"], r["se_digits"])
        r["factor"] = factor(r["printed_se"], r["se_digits"], r["redone_se"])
    return good


def by_system(pairs, good):
    """System, pairs, right coefficients, and wrong errors beside them."""
    for system in [*sorted({r["system"] for r in pairs}), "all"]:
        mine = [r for r in pairs if system in (r["system"], "all")]
        kept = [r for r in good if system in (r["system"], "all")]
        yield system, len(mine), len(kept), sum(not r["ok"] for r in kept)


def test(good):
    """The columns, those with a wrong error, those with two or more
    coefficients, and those in which one factor fits."""
    columns = defaultdict(list)
    for r in good:
        columns[r["paper"], r["system"], r["table"], r["column"], r["panel"]].append(r)
    wrong = {k: v for k, v in columns.items() if any(not r["ok"] for r in v)}
    tested = {k: v for k, v in wrong.items() if len(v) > 1}
    passed = {k: v for k, v in tested.items() if one_factor([r["factor"] for r in v])}
    return columns, wrong, tested, passed


def by_luck(columns, tested, near):
    """How many would pass with standard errors drawn from other columns."""
    draw, passes = random.Random(SEED), 0
    everyone = [(key, r["factor"]) for key, rows in columns.items() for r in rows]
    pools = {}
    for key in tested:
        if near:
            pools[key] = [f for k, f in everyone if k[:2] == key[:2] and k != key]
        else:
            pools[key] = [f for k, f in everyone if k[0] != key[0]]
    for _ in range(TIMES):
        for key, rows in tested.items():
            if pools[key]:
                passes += one_factor([draw.choice(pools[key]) for _ in rows])
    return passes / TIMES


def main(source, target):
    pairs = list(read(source))
    good = with_the_coefficient(pairs)
    target = pathlib.Path(target)

    print(f"{'system':<32}{'pairs':>8}{'right b':>9}{'wrong se':>10}{'share':>8}")
    systems = list(by_system(pairs, good))
    for system, all_, kept, wrong in systems:
        print(f"{system:<32}{all_:>8}{kept:>9}{wrong:>10}{wrong / kept:>8.1%}")
    if len(good) < len(pairs):
        with open(target / "redone_systems.csv", "w", newline="", encoding="utf-8") as out:
            rows = csv.writer(out, lineterminator="\n")
            rows.writerow(["system", "pairs", "right_coefficient", "wrong_standard_error"])
            rows.writerows(systems)
        with open(source, encoding="utf-8", newline="") as lines, \
                open(target / "redone_pairs.csv", "w", newline="", encoding="utf-8") as out:
            lines = csv.DictReader(lines)
            rows = csv.DictWriter(out, lines.fieldnames, lineterminator="\n")
            rows.writeheader()
            for r in lines:
                if float(r["printed_se"]) > 0 and float(r["redone_se"]) > 0 and right(
                        float(r["redone"]), float(r["printed"]), int(r["digits"])):
                    rows.writerow(r)

    columns, wrong, tested, passed = test(good)
    print(f"\ncolumns with a right coefficient: {len(columns)}")
    print(f"  with a wrong standard error:    {len(wrong)}")
    print(f"  of one coefficient only:        {len(wrong) - len(tested)}")
    print(f"  tested:                         {len(tested)}")
    print(f"  one factor fits:                {len(passed)}, in {len({k[0] for k in passed})} papers")
    for name, near in (("of the same paper and system", True), ("of any other paper", False)):
        print(f"  by luck, with columns {name}: {by_luck(columns, tested, near):.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
