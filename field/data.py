"""Inputs for packages in other languages, and the comparison of what they give with the answer key.

    python field/data.py write inputs.json
    python field/data.py compare inputs.json outputs.json
"""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from bank.check import call, load  # noqa: E402
from bank.entries import ENTRIES  # noqa: E402

NAMES = {
    "kaplan_meier": ("time", "event"), "logrank_test": ("time", "event", "group"), "cox_regression": ("time", "event", "X"),
    "icc_agreement": ("ratings",), "random_effects": ("estimate", "variance"), "mantel_haenszel": ("tables",),
    "benjamini_hochberg": ("p",), "ols_cluster": ("y", "X", "cluster"), "ols_two_way_cluster": ("y", "X", "first", "second"),
    "stratified_mean": ("y", "stratum", "stratum_size"),
}


def drawn(method, rng):
    n = 40
    if method in ("kaplan_meier", "logrank_test", "cox_regression"):
        X = np.column_stack([rng.normal(size=n), rng.integers(0, 2, n)]).round(3)
        time, event = np.ceil(rng.exponential(10 * np.exp(-0.4 * X[:, 0]))).astype(int), (rng.random(n) < 0.7).astype(int)
        return {"kaplan_meier": (time, event), "logrank_test": (time, event, rng.integers(0, 2, n)), "cox_regression": (time, event, X)}[method]
    if method == "icc_agreement":
        s, r = rng.integers(8, 20), rng.integers(3, 6)
        return ((rng.normal(5, 2, (s, 1)) + rng.normal(0, 1, (1, r)) + rng.normal(0, 1, (s, r))).round(2),)
    if method == "random_effects":
        k = rng.integers(5, 13)
        v = rng.uniform(0.01, 0.2, k).round(4)
        return rng.normal(0.3, np.sqrt(0.05 + v)).round(4), v
    if method == "mantel_haenszel":
        return (rng.integers(3, 40, (rng.integers(3, 8), 2, 2)),)
    if method == "benjamini_hochberg":
        return (np.minimum(1, rng.beta(0.6, 2, rng.integers(6, 25))).round(5),)
    g = rng.integers(0, 9, 120)
    x = rng.normal(size=120) + rng.normal(size=9)[g]
    y = 1 + 0.5 * x + rng.normal(size=120) + rng.normal(size=9)[g]
    X = np.column_stack([np.ones(120), x.round(4)])
    if method == "ols_cluster":
        return y.round(4), X, g
    if method == "ols_two_way_cluster":
        return y.round(4), X, g, rng.integers(0, 12, 120)
    s = rng.integers(0, 4, 60)
    s[:8] = [0, 0, 1, 1, 2, 2, 3, 3]
    return rng.normal(10 + s, 2).round(3), np.array(list("abcd"))[s], {k: int(v) for k, v in zip("abcd", rng.integers(80, 400, 4))}


def write(path):
    out = {}
    for i, method in enumerate(NAMES):
        rng = np.random.default_rng(1000 + i)
        sets = [e.arguments() for e in ENTRIES[method].examples if method != "ols_two_way_cluster"] + [drawn(method, rng) for _ in range(20)]
        out[method] = [dict(zip(NAMES[method], [a if isinstance(a, dict) else np.asarray(a).tolist() for a in s])) for s in sets]
    json.dump(out, open(path, "w"))


def compare(inputs, outputs):
    inputs = json.load(open(inputs))
    for r in json.load(open(outputs)):
        method, ours = r["method"], load(r["method"])
        wrong, worst, first = {}, {}, None
        for i, (given, got) in enumerate(zip(inputs[method], r["out"])):
            right = call(ours, [given[n] for n in NAMES[method]])
            if method == "kaplan_meier" and "time" in got:
                t, keep = np.ravel(got["time"]).astype(float), []
                for d in np.ravel(right["time"]):
                    keep.append(int(np.flatnonzero(t <= d)[-1]) if (t <= d).any() else -1)
                got = {k: [np.ravel(v)[j] if j >= 0 else np.nan for j in keep] for k, v in got.items() if k not in ("time", "failed")}
            if "failed" in got:
                wrong.setdefault("failed: " + str(got["failed"])[:160], []).append(i)
                continue
            for k, v in got.items():
                a, b = np.ravel(np.asarray(v, dtype=float)), np.ravel(np.asarray(right[k], dtype=float))
                same = len(a) == len(b) and np.allclose(a, b, rtol=2e-4, atol=1e-6, equal_nan=True)
                if not same:
                    wrong.setdefault(k, []).append(i)
                    first = first or (i, k, a[:4].round(5).tolist(), b[:4].round(5).tolist())
        print(json.dumps({"package": r["package"], "version": r["version"], "method": method, "sets": len(r["out"]),
                          "differs": {k: len(v) for k, v in wrong.items()}, "first": first}))


if __name__ == "__main__":
    write(sys.argv[2]) if sys.argv[1] == "write" else compare(*sys.argv[2:])
