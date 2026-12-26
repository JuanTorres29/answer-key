"""Reads what each function gave and sorts it: right, another convention, wrong, or not called.

    python -m experiment.by_hand.judge <folder with the answers>      # writes verdicts.json

A number counts if it is anywhere in what the function returns, so some wrong ones could pass by
chance. To know how many, the answers that passed were multiplied by 1.037, 0.951 and 1.113, and then
13, 17 and 5 of 1,488 still passed. Two that had passed because they return hundreds of numbers were
read and taken out.
"""

import collections
import json
import pathlib
import re
import sys

import numpy as np
from scipy import stats

WORK = pathlib.Path(__file__).resolve().parents[2] / ".cache" / "by_hand"
RIGHT = json.loads((WORK / "right.json").read_text())
CASES = {c["id"]: c for c in json.loads((WORK / "cases.json").read_text(encoding="utf-8"))}


NOW = {}


def nums(v):
    return np.array([np.nan if x is None else x for x in v], float)


def has(leaves, value, tol=6e-4):
    """The number is somewhere in the result, rounded to three decimals at worst."""
    return any(np.any(np.abs(nums(v) - value) <= max(tol, 1e-4 * abs(value))) for _, v in leaves)


def follows(leaves, values, tol=6e-4):
    """All the values, in that order, are in one of the arrays (with others between them)."""
    for _, v in leaves:
        a, i = nums(v), 0
        if len(a) < len(values):
            continue
        for x in a:
            if i < len(values) and abs(x - values[i]) <= max(tol, 1e-4 * abs(values[i])):
                i += 1
        if i == len(values):
            return True
    return False


def equal(leaves, values, tol=6e-4):
    for _, v in leaves:
        a = nums(v)
        if len(a) == len(values) and np.all(
            np.abs(a - np.array(values)) <= np.maximum(tol, 1e-4 * np.abs(values))
        ):
            return True
    return False


def kaplan_meier(data, l):
    r = RIGHT["kaplan_meier"]
    if "median" in NOW["name"]:
        return "right: median" if has(l, 23) else None
    for s in (r["survival"], [1 - s for s in r["survival"]], [100 * s for s in r["survival"]]):
        if follows(l, s):
            return "right"
    if " at 10" in NOW["form"] and (has(l, r["survival"][2]) or has(l, 1 - r["survival"][2])):
        return "right: at one time"
    if all(
        "event" not in x and "cens" not in x and "obs" not in x
        for x in (p["name"].lower() for p in NOW["params"])
    ) and follows(l, r["no censoring"][:6]):
        return "right: no censoring"
    return None


def logrank_test(data, l):
    r = RIGHT["logrank_test"]
    if (
        has(l, r["chi2"], 0.006)
        or has(l, r["z"], 0.002)
        or has(l, -r["z"], 0.002)
        or has(l, r["p"], 2e-8)
    ):
        return "right"
    if (has(l, r["O-E"], 1e-3) or has(l, -r["O-E"], 1e-3)) and has(l, r["V"], 1e-3):
        return "right: its two sums"
    if NOW["form"].startswith("t1-t2 ") and has(l, r["no censoring"], 0.006):
        return "right: no censoring"
    for other in ("sum of (O-E)2/E", "Yates", "no correction for ties"):
        if (
            has(l, r[other], 0.006)
            or other == "sum of (O-E)2/E"
            and has(l, r["p of the sum"], 5e-8)
        ):
            return "other: " + other
    return None


def benjamini_hochberg(data, l):
    r, mixed = RIGHT["benjamini_hochberg"], data.startswith("mixed")
    if equal(l, r["adjusted mixed"] if mixed else r["adjusted"]):
        return "right"
    if follows(l, r["adjusted"]):
        return "right" if not mixed else "other: adjusted, in sorted order"
    # only the decision: with 0.065 the step-up rule rejects eight, though the sixth is over its own line
    alpha = float(data.split()[-1])
    many = sum(q <= alpha for q in r["adjusted"])
    want = [q <= alpha for q in (r["adjusted mixed"] if mixed else r["adjusted"])]
    for _, v in l:
        a = nums(v)
        if len(a) == 15 and set(np.unique(a)) <= {0.0, 1.0} and np.array_equal(a == 1, want):
            return "right"
        if (
            len(a) == many
            and len(a) > 1
            and (
                sorted(a) == sorted(np.flatnonzero(want))
                or np.allclose(sorted(a), sorted(p for p, w in zip(P[data], want) if w))
            )
        ):
            return "right"
        if len(a) == 1 and any(
            abs(a[0] - t) < 1e-9
            for t in (max(p for p, w in zip(P[data], want) if w), many * alpha / 15)
        ):
            return "right"
    if equal(l, r["raw p m/i"]) or follows(l, r["raw p m/i"]):
        return "wrong: without the step that keeps the order"
    naive = [p <= (i + 1) * alpha / 15 for i, p in enumerate(sorted(P[data]))]
    for _, v in l:
        a = nums(v)
        if (
            alpha > 0.06
            and len(a) == 15
            and set(np.unique(a)) <= {0.0, 1.0}
            and a.sum() == sum(naive) != many
        ):
            return "wrong: rejects one by one"
    return None


P = {
    k: v["p"] for k, v in json.loads((WORK / "data.json").read_text())["benjamini_hochberg"].items()
}


def random_effects(data, l):
    r = RIGHT["random_effects"][data]
    back = lambda m: has(l, m) or has(l, np.exp(m), 1e-3) or has(l, np.tanh(m), 5e-4)
    if data == "alike":
        if has(l, r["raw tau2"], 2e-5) or has(l, r["raw se"], 2e-5):
            return "wrong: a negative variance"
        return (
            "right"
            if back(r["mean"]) or any(len(v) and any(x == 0 for x in v) for _, v in l)
            else None
        )
    if back(r["mean"]) or has(l, r["mean"] / r["se"], 1e-3):
        return "right"
    if has(l, r["tau2"], 6e-5) or has(l, np.sqrt(r["tau2"]), 1e-4):
        return "right" if not has(l, r["fixed"]) else "right: tau2 only"
    for k in ("REML", "ML", "PM", "HO", "SJ"):
        if back(r[k]["mean"]) or has(l, r[k]["tau2"], 2e-5):
            return "right: " + k
    return None


def mantel_haenszel(data, l):
    r = RIGHT["mantel_haenszel"]
    if has(l, r["OR"]) or has(l, r["1/OR"]) or has(l, r["log OR"]) or has(l, -r["log OR"]):
        return "right"
    if (
        has(l, r["chi2"], 2e-3)
        or has(l, r["chi2 corrected"], 2e-3)
        or any(
            has(l, stats.chi2.sf(r[k], 1), 2e-5)
            or has(l, r[k] ** 0.5, 1e-3)
            or has(l, -r[k] ** 0.5, 1e-3)
            for k in ("chi2", "chi2 corrected")
        )
    ):
        return "right"
    for k in ("RR", "RD", "RR columns"):
        if (
            has(l, r[k], 5e-5)
            or r[k] > 0
            and (has(l, 1 / r[k], 5e-5) or has(l, np.log(r[k]), 5e-5))
        ):
            return "other: " + k
    return None


def icc_agreement(data, l):
    for which in ("four", "two", "turned"):
        got = [k for k, v in RIGHT["icc_agreement"][which].items() if has(l, v, 5e-4)]
        if got:
            return ("right: " if which != "turned" else "turned: ") + ", ".join(got)
    if (has(l, 11.2417) and has(l, 1.0194) or has(l, 7.5333) and has(l, 1.4)) and re.search(
        "component|square|anova", NOW["name"]
    ):
        return "right: mean squares"
    if has(l, 0.58042, 5e-5):
        return "other: Fisher 1925"
    return None


def shows(l, est, se, tol):
    """The standard error, or a number that comes straight from it."""
    return (
        has(l, se, tol)
        or has(l, se**2, tol * se)
        or has(l, 100 * se, 100 * tol)
        or has(l, est / se, 20 * tol * abs(est) / se)
        or any(
            has(l, est - q * se, 3 * tol)
            and has(l, est + q * se, 3 * tol)
            or has(l, q * se, 3 * tol)
            for q in (1.96, 1.959964, 2.306004)
        )
    )


def ols_cluster(data, l):
    r = RIGHT["ols_cluster"]
    sets = [("", r["se"], r["beta"])] + (
        [("x alone, ", r["se x alone"], [r["beta x alone"]])] if data == "x alone" else []
    )
    for word, ses, beta in sets:
        for name, se in ses.items():
            if (
                equal(l, se, 2e-5)
                and len(se) > 1
                or equal(l, [s * s for s in se], 1e-6)
                and len(se) > 1
                or shows(l, beta[-1], se[-1], 1e-5)
            ):
                return "right: " + word + name
    for name, se in r["mean"].items():
        if name not in ("plain", "mean") and shows(l, r["mean"]["mean"], se, 1e-5):
            return "right: of the mean, " + name
    for name, q in (
        ("CR0", 1),
        ("G/(G-1)", 9 / 8),
        ("Stata", 9 / 8 * 119 / 118),
        ("over n", 1 / 120),
        ("over n, G/(G-1)", 9 / 8 / 120),
    ):
        m = [x * q for x in r["meat"]]
        if (
            equal(l, m, 1e-4 * max(m))
            or equal(l, [m[0], m[3]], 1e-4 * max(m))
            or equal(l, [m[0] ** 0.5, m[3] ** 0.5], 1e-3)
        ):
            return "right: meat, " + name
    if has(l, r["plain"][1], 1e-5) or has(l, r["mean"]["plain"], 1e-5):
        return "wrong: not clustered"
    return None


def mack_chain_ladder(data, l):
    r = RIGHT["mack_chain_ladder"]
    if (
        any(has(l, v, 60) for v in (r["reserve"], r["total ultimate"]))
        or follows(l, r["ultimate"][1:], 60)
        or follows(l, r["ultimate"][1:][::-1], 60)
        or follows(l, r["reserves"][1:], 60)
    ):
        return "right"
    if follows(l, r["factors"], 1e-3):
        return "right: factors"
    return None


def main():
    folder = pathlib.Path(sys.argv[1])
    out, counts = {}, collections.defaultdict(collections.Counter)
    for f in sorted(folder.glob("*.json")):
        case = CASES[f.stem]
        try:
            tries = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            tries = []
        judge, sets = globals()[case["method"]], {}
        NOW.clear()
        NOW.update(case)
        tries = [x for x in tries if x[1] != "faults"]
        for data, form, got in tries:
            if isinstance(got, dict):
                sets.setdefault(data, {"says": None, "runs": 0, "errors": []})["errors"].append(
                    f"{form}: {got.get('error', 'a dictionary')}"
                )
                continue
            s = sets.setdefault(data, {"says": None, "runs": 0, "errors": []})
            if not got:
                continue
            s["runs"] += 1
            NOW["form"] = form
            says = judge(data, got)
            rank = lambda v: (
                0
                if v is None
                else 1 if v.startswith("wrong") else 2 if v.startswith(("other", "turned")) else 3
            )
            if rank(says) > rank(s["says"]):
                s["says"], s["form"], s["got"] = says, form, got
            elif s["says"] is None:
                s.setdefault("first", [form, got])
        if (
            case["method"] == "icc_agreement"
            and sets.get("two", {}).get("says")
            and not (sets.get("judges") or {}).get("says")
        ):
            if not sets.get("judges", {}).get("runs") or re.search(
                r"two (rat|cod|jud)|pair|both|retest|exactly 2|two-rater|k ?= ?2|a, ?b|n x 2",
                (case["doc"] + " ".join(p["name"] for p in case["params"])).lower(),
            ):
                sets.pop("judges", None)
        if case["method"] == "ols_cluster" and sets.get("random", {}).get("says", "") != sets.get(
            "x alone", {}
        ).get("says", ""):
            fine = [
                k
                for k in ("random", "x alone")
                if (sets.get(k, {}).get("says") or "").startswith("right")
            ]
            if len(fine) == 1:
                sets = {fine[0]: sets[fine[0]]}
        good = [s["says"] for s in sets.values()]
        ran = any(s["runs"] for s in sets.values())
        if not ran:
            verdict = "could not be called"
        elif all(g and not g.startswith(("wrong", "other", "turned")) for g in good):
            verdict = "right"
        elif any(g and g.startswith("wrong") for g in good):
            verdict = next(g for g in good if g and g.startswith("wrong"))
        elif all(good):
            verdict = next(g for g in good if g.startswith(("other", "turned")))
        elif any(good):
            verdict = "right in some: " + ", ".join(k for k, s in sets.items() if s["says"])
        else:
            verdict = "to read"
        out[f.stem] = {"verdict": verdict, "sets": sets}
        counts[case["method"]][verdict.split(":")[0]] += 1
    (WORK / "verdicts.json").write_text(json.dumps(out), encoding="utf-8")
    for m, c in counts.items():
        print(m, sum(c.values()), dict(c.most_common()))
    print("all", dict(sum((c for c in counts.values()), collections.Counter()).most_common()))


if __name__ == "__main__":
    main()
