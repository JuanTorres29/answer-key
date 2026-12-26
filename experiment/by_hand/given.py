"""The data that each function gets, and the numbers that count as right.

    python -m experiment.by_hand.given      # writes data.json, right.json and the box for run.sh

The data are the published examples of the keys, once in the order of the source and once mixed,
and made-up data for clustered errors. The right numbers are the published ones, and those of every
other accepted way that a function could follow.
"""

import json
import pathlib
import shutil

import numpy as np
from scipy import optimize, stats

from bank import data

WORK = pathlib.Path(__file__).resolve().parents[2] / ".cache" / "by_hand"

rng = np.random.default_rng(7)
six_t, six_e = map(np.array, zip(*data.SIX_MP))
other = [getattr(data, n) for n in dir(data) if "PLACEBO" in n or "CONTROL" in n][0]
pla = np.array(other)
pla_t, pla_e = (pla[:, 0], pla[:, 1]) if pla.ndim == 2 else (pla, np.ones(len(pla), int))
six_t, six_e, pla_t, pla_e = (np.array(v).astype(int) for v in (six_t, six_e, pla_t, pla_e))


def arms(mix):
    a, b = (
        (rng.permutation(len(six_t)), rng.permutation(len(pla_t)))
        if mix
        else (np.arange(len(six_t)), np.arange(len(pla_t)))
    )
    d = {"t1": six_t[a], "e1": six_e[a], "t2": pla_t[b], "e2": pla_e[b]}
    both = rng.permutation(len(a) + len(b)) if mix else np.arange(len(a) + len(b))
    d["time"] = np.concatenate([d["t1"], d["t2"]])[both]
    d["event"] = np.concatenate([d["e1"], d["e2"]])[both]
    d["group"] = np.concatenate([np.zeros(len(a), int), np.ones(len(b), int)])[both]
    return d


def one_arm(mix):
    o = rng.permutation(len(six_t)) if mix else np.arange(len(six_t))
    return {
        "time": six_t[o],
        "event": six_e[o],
        "at": 10,
        "grid": np.array([6, 7, 10, 13, 16, 22, 23]),
        "horizon": 35,
    }


p15 = np.array(data.FIFTEEN_P)
shuffled = rng.permutation(15)
y, v = np.array(data.STUDY_EFFECT), np.array(data.STUDY_VARIANCE)
z = stats.norm.ppf(0.975)
near = np.array(
    [0.31, 0.42, 0.25, 0.36, 0.29, 0.40]
)  # studies that differ less than chance alone would make them: tau2 is 0
tables = np.array(data.BERKELEY)
a, b, c, d = tables[:, 0, 0], tables[:, 0, 1], tables[:, 1, 0], tables[:, 1, 1]
judges = np.array(data.JUDGES, float)
n, k = judges.shape
tri = np.array([list(r) + [np.nan] * (10 - len(r)) for r in data.TAYLOR_ASHE], float)

G = 9
g = rng.integers(0, G, 120)
g[:G] = np.arange(G)
x = rng.normal(size=120) + rng.normal(size=G)[g]
yy = 1 + 0.5 * x + rng.normal(size=120) + rng.normal(size=G)[g]
X = np.column_stack([np.ones(120), x])
beta = np.linalg.lstsq(X, yy, rcond=None)[0]
e = yy - X @ beta
bread = np.linalg.inv(X.T @ X)

means = yy - yy.mean()
sums, counts = np.array([yy[g == j].sum() for j in range(G)]), np.array(
    [np.sum(g == j) for j in range(G)]
)
flat = {
    "y": yy,
    "cluster": g,
    "sums": sums,
    "counts": counts,
    "infl": means,
    "names": ["const", "x"],
}
x1 = x[:, None]
b1 = float(x @ yy / (x @ x))
e1 = yy - x * b1

DATA = {
    "kaplan_meier": {"sorted": one_arm(False), "mixed": one_arm(True)},
    "logrank_test": {"sorted": arms(False), "mixed": arms(True)},
    "benjamini_hochberg": {
        "sorted 0.05": {"p": p15, "alpha": 0.05, "m": 15, "z": stats.norm.isf(p15 / 2)},
        "sorted 0.065": {"p": p15, "alpha": 0.065, "m": 15, "z": stats.norm.isf(p15 / 2)},
        "mixed 0.065": {
            "p": p15[shuffled],
            "alpha": 0.065,
            "m": 15,
            "z": stats.norm.isf(p15[shuffled] / 2),
        },
    },
    "random_effects": {
        "six": {
            "effect": y,
            "var": v,
            "se": np.sqrt(v),
            "weight": 1 / v,
            "low": y - z * np.sqrt(v),
            "high": y + z * np.sqrt(v),
            "n": np.full(6, 100),
            "r": np.tanh(y),
            "nr": 3 + 1 / v,
            "effects": y[:, None],
            "vars": v[:, None],
            "ses": np.sqrt(v)[:, None],
            "ratio": np.exp(y),
            "ratio low": np.exp(y - z * np.sqrt(v)),
            "ratio high": np.exp(y + z * np.sqrt(v)),
        },
        "alike": {
            "effect": near,
            "var": v,
            "se": np.sqrt(v),
            "weight": 1 / v,
            "low": near - z * np.sqrt(v),
            "high": near + z * np.sqrt(v),
            "n": np.full(6, 100),
            "r": np.tanh(near),
            "nr": 3 + 1 / v,
            "effects": near[:, None],
            "vars": v[:, None],
            "ses": np.sqrt(v)[:, None],
            "ratio": np.exp(near),
            "ratio low": np.exp(near - z * np.sqrt(v)),
            "ratio high": np.exp(near + z * np.sqrt(v)),
        },
    },
    "mantel_haenszel": {
        "berkeley": {
            "tables": tables,
            "a": a,
            "b": b,
            "c": c,
            "d": d,
            "n1": a + b,
            "n2": c + d,
            "ind_s": np.repeat(np.arange(6), tables.sum(axis=(1, 2))),
            "ind_y": np.concatenate([np.repeat([1, 1, 0, 0], t.ravel()) for t in tables]),
            "ind_x": np.concatenate([np.repeat([1, 0, 1, 0], t.ravel()) for t in tables]),
        }
    },
    "icc_agreement": {
        "judges": {
            "ratings": judges,
            "x": judges[:, 0],
            "y": judges[:, 3],
            "long_s": np.repeat(np.arange(n), k),
            "long_r": np.tile(np.arange(k), n),
            "long_v": judges.ravel(),
        },
        "two": {
            "ratings": judges[:, [0, 3]],
            "x": judges[:, 0],
            "y": judges[:, 3],
            "long_s": np.repeat(np.arange(n), 2),
            "long_r": np.tile(np.arange(2), n),
            "long_v": judges[:, [0, 3]].ravel(),
        },
    },
    "ols_cluster": {
        "random": {
            "X": X,
            "y": yy,
            "resid": e,
            "cluster": g,
            "beta": beta,
            "xtxinv": bread,
            "scores": X * e[:, None],
            "n": 120,
            "k": 2,
            **flat,
        },
        "x alone": {
            "X": x1,
            "y": yy,
            "resid": e1,
            "cluster": g,
            "beta": np.array([b1]),
            "xtxinv": np.array([[1 / (x @ x)]]),
            "scores": x1 * e1[:, None],
            "n": 120,
            "k": 1,
            **flat,
            "names": ["x"],
        },
    },
    "mack_chain_ladder": {"taylor ashe": {"triangle": tri}},
}


def survival(t, e):
    out, s = [], 1.0
    for u in np.unique(t[e == 1]):
        s *= 1 - np.sum((t == u) & (e == 1)) / np.sum(t >= u)
        out.append(s)
    return out


def no_censoring():
    a, b = six_t, pla_t
    O = E = V = 0.0
    for u in np.unique(np.r_[a, b]):
        n1, n2 = np.sum(a >= u), np.sum(b >= u)
        n, dd = n1 + n2, np.sum(a == u) + np.sum(b == u)
        O, E = O + np.sum(a == u), E + dd * n1 / n
        V += dd * n1 * n2 * (n - dd) / (n * n * (n - 1)) if n > 1 else 0
    return (O - E) ** 2 / V


def logrank():
    t, e, gr = arms(False)["time"], arms(False)["event"], arms(False)["group"]
    O = E = V = V0 = 0.0
    E2 = 0.0
    for u in np.unique(t[e == 1]):
        n0, n1 = np.sum((t >= u) & (gr == 0)), np.sum((t >= u) & (gr == 1))
        dd = np.sum((t == u) & (e == 1))
        O += np.sum((t == u) & (e == 1) & (gr == 0))
        N = n0 + n1
        E += dd * n0 / N
        E2 += dd * n1 / N
        V += dd * (n0 / N) * (n1 / N) * (N - dd) / (N - 1) if N > 1 else 0
        V0 += dd * (n0 / N) * (n1 / N)
    chi, approx = (O - E) ** 2 / V, (O - E) ** 2 / E + (O - E) ** 2 / E2
    return {
        "chi2": chi,
        "z": np.sqrt(chi),
        "p": stats.chi2.sf(chi, 1),
        "sum of (O-E)2/E": approx,
        "p of the sum": stats.chi2.sf(approx, 1),
        "no correction for ties": (O - E) ** 2 / V0,
        "Yates": (abs(O - E) - 0.5) ** 2 / V,
        "no censoring": no_censoring(),
        "O-E": O - E,
        "V": V,
    }


def estimate(y, v, kind):
    def at(t):
        w = 1 / (v + t)
        m = np.sum(w * y) / w.sum()
        return m, w, np.sum(w * (y - m) ** 2)

    def loss(t):
        m, w, q = at(t)
        return 0.5 * (np.log(v + t).sum() + q + (np.log(w.sum()) if kind == "REML" else 0))

    if kind == "PM":
        t = optimize.brentq(lambda t: at(t)[2] - len(y) + 1, 0, 9) if at(0)[2] > len(y) - 1 else 0.0
    elif kind == "HO":
        t = max(0, np.var(y, ddof=1) - v.mean())
    elif kind == "SJ":
        t0 = np.var(y)
        r = v / t0 + 1
        m = np.sum(y / r) / np.sum(1 / r)
        t = np.sum((y - m) ** 2 / r) / (len(y) - 1)
    else:
        t = optimize.minimize_scalar(
            loss, bounds=(0, 1), method="bounded", options={"xatol": 1e-12}
        ).x
        t = 0.0 if loss(0) <= loss(t) else t
    m, w, _ = at(t)
    return {"tau2": t, "mean": m, "se": w.sum() ** -0.5}


def bh(p):
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    out = np.empty(len(p))
    out[o] = np.minimum(q, 1)
    return out


def laird(y, v):
    w = 1 / v
    fixed = np.sum(w * y) / w.sum()
    Q = np.sum(w * (y - fixed) ** 2)
    C = w.sum() - np.sum(w**2) / w.sum()
    raw = (Q - 5) / C
    tau2 = max(0, raw)
    ws = 1 / (v + tau2)
    mean, se = np.sum(ws * y) / ws.sum(), np.sqrt(1 / ws.sum())
    wn = 1 / (v + raw)
    return {
        "mean": mean,
        "se": se,
        "tau2": tau2,
        "Q": Q,
        "I2": max(0, 100 * (Q - 5) / Q),
        "low": mean - z * se,
        "high": mean + z * se,
        "fixed": fixed,
        "fixed se": np.sqrt(1 / w.sum()),
        "raw tau2": raw,
        "raw mean": np.sum(wn * y) / wn.sum(),
        "raw se": np.sqrt(1 / wn.sum()),
        "plain mean": y.mean(),
    }


N = tables.sum(axis=(1, 2))
R, S = np.sum(a * d / N), np.sum(b * c / N)
n1, n2 = a + b, c + d
m1 = a + c
Ea, Va = n1 * m1 / N, n1 * n2 * m1 * (N - m1) / (N**2 * (N - 1))


def icc(m):
    n, k = m.shape
    gm = m.mean()
    msr = k * np.sum((m.mean(1) - gm) ** 2) / (n - 1)
    msc = n * np.sum((m.mean(0) - gm) ** 2) / (k - 1)
    mse = (np.sum((m - gm) ** 2) - msr * (n - 1) - msc * (k - 1)) / ((n - 1) * (k - 1))
    msw = (np.sum((m - gm) ** 2) - msr * (n - 1)) / (n * (k - 1))
    return {
        "ICC(1,1)": (msr - msw) / (msr + (k - 1) * msw),
        "ICC(2,1)": (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n),
        "ICC(3,1)": (msr - mse) / (msr + (k - 1) * mse),
        "ICC(1,k)": (msr - msw) / msr,
        "ICC(2,k)": (msr - mse) / (msr + (msc - mse) / n),
        "ICC(3,k)": (msr - mse) / msr,
    }


def cluster(X=X, e=e, bread=bread):
    out, n, k = {}, 120, X.shape[1]
    s = np.array([X[g == j].T @ e[g == j] for j in range(G)])
    base = bread @ (s.T @ s) @ bread
    f = {
        "CR0": 1,
        "G/(G-1)": G / (G - 1),
        "Stata": G / (G - 1) * (n - 1) / (n - k),
        "n/(n-k)": n / (n - k),
        "G/(G-1) n/(n-k)": G / (G - 1) * n / (n - k),
    }
    for name, q in f.items():
        out[name] = np.sqrt(np.diag(base * q)).tolist()
    for name, power in (("CR2", -0.5), ("CR3", -1)):
        m = np.zeros((k, k))
        for j in range(G):
            Xg = X[g == j]
            val, vec = np.linalg.eigh(np.eye(len(Xg)) - Xg @ bread @ Xg.T)
            u = Xg.T @ (vec @ np.diag(np.clip(val, 1e-12, None) ** power) @ vec.T) @ e[g == j]
            m += np.outer(u, u)
        out[name] = np.sqrt(np.diag(bread @ m @ bread)).tolist()
        out[name + " (G-1)/G"] = np.sqrt(np.diag(bread @ m @ bread) * (G - 1) / G).tolist()
    return out


def cluster_mean():
    m = yy.mean()
    s = np.array([np.sum(yy[g == j] - m) for j in range(G)])
    base = np.sum(s**2) / 120**2
    each = np.sum(means**2) / 120**2
    clt = np.var(yy, ddof=1) / 120
    left = np.array([yy[g != j].mean() for j in range(G)])
    H = [
        np.sum(s_**2 / (1 - n_ / 120) ** q) for q, (s_, n_) in ((1, (s, counts)), (2, (s, counts)))
    ]
    return {
        "Miller": np.sqrt(clt + base - each),
        "Miller G/(G-1)": np.sqrt((clt + base - each) * G / (G - 1)),
        "jackknife": np.sqrt((G - 1) / G * np.sum((left - left.mean()) ** 2)),
        "jackknife around the mean": np.sqrt((G - 1) / G * np.sum((left - m) ** 2)),
        "CR2": np.sqrt(H[0]) / 120,
        "CR3": np.sqrt(H[1]) / 120,
        "CR3 (G-1)/G": np.sqrt(H[1] * (G - 1) / G) / 120,
        "G/(G-1) n/(n-1)": np.sqrt(base * G / (G - 1) * 120 / 119),
        "n/(n-1)": np.sqrt(base * 120 / 119),
        "CR0": np.sqrt(base),
        "G/(G-1)": np.sqrt(base * G / (G - 1)),
        "Stata": np.sqrt(base * G / (G - 1) * 119 / 119),
        "of the means": np.std([yy[g == j].mean() for j in range(G)], ddof=1) / 3,
        "plain": np.std(yy, ddof=1) / np.sqrt(120),
        "mean": m,
    }


def meat():
    s = np.array([X[g == j].T @ e[g == j] for j in range(G)])
    return np.ravel(s.T @ s).tolist()


def ladder():
    J = tri.shape[0]
    f = [np.nansum(tri[: J - j - 1, j + 1]) / np.nansum(tri[: J - j - 1, j]) for j in range(J - 1)]
    last = np.array([tri[i, J - 1 - i] for i in range(J)])
    ultimate = np.array([last[i] * np.prod(f[J - 1 - i :]) for i in range(J)])
    return {
        "factors": f,
        "ultimate": ultimate.tolist(),
        "reserve": float((ultimate - last).sum()),
        "reserves": (ultimate - last).tolist(),
        "total ultimate": float(ultimate.sum()),
        "se total": 2447094.86,
    }


RIGHT = {
    "kaplan_meier": {
        "survival": survival(six_t, six_e),
        "no censoring": survival(six_t, np.ones(21, int)),
    },
    "logrank_test": logrank(),
    "benjamini_hochberg": {
        "adjusted": bh(p15).tolist(),
        "adjusted mixed": bh(p15[shuffled]).tolist(),
        "raw p m/i": (p15 * 15 / np.arange(1, 16)).tolist(),
        "order": shuffled.tolist(),
    },
    "random_effects": {
        "six": {**laird(y, v), **{k: estimate(y, v, k) for k in ("REML", "ML", "PM", "HO", "SJ")}},
        "alike": laird(near, v),
    },
    "mantel_haenszel": {
        "OR": R / S,
        "1/OR": S / R,
        "log OR": np.log(R / S),
        "chi2": (a.sum() - Ea.sum()) ** 2 / Va.sum(),
        "chi2 corrected": (abs(a.sum() - Ea.sum()) - 0.5) ** 2 / Va.sum(),
        "RR": np.sum(a * n2 / N) / np.sum(c * n1 / N),
        "RD": np.sum((a * n2 - c * n1) / N) / np.sum(n1 * n2 / N),
        "RR columns": np.sum(a * (b + d) / N) / np.sum(b * (a + c) / N),
    },
    "icc_agreement": {"four": icc(judges), "two": icc(judges[:, [0, 3]]), "turned": icc(judges.T)},
    "ols_cluster": {
        "se": cluster(),
        "mean": cluster_mean(),
        "se x alone": cluster(x1, e1, np.array([[1 / (x @ x)]])),
        "beta x alone": b1,
        "meat": meat(),
        "beta": beta.tolist(),
        "plain": np.sqrt(np.diag(bread) * (e @ e) / 118).tolist(),
    },
    "mack_chain_ladder": ladder(),
}


def plain(o):
    return o.tolist() if hasattr(o, "tolist") else str(o)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "data.json").write_text(json.dumps(DATA, default=plain))
    (WORK / "right.json").write_text(json.dumps(RIGHT, default=plain, indent=1))
    box = WORK / "box"
    (box / "cases").mkdir(parents=True, exist_ok=True)
    shutil.copy(WORK / "data.json", box)
    shutil.copy(pathlib.Path(__file__).with_name("call.py"), box)
    for c in json.loads((WORK / "cases.json").read_text(encoding="utf-8")):
        if not c["asks"] and not c["strange"]:
            only = {k: c[k] for k in ("method", "name", "params", "parts", "doc")}
            (box / "cases" / (c["id"] + ".json")).write_text(json.dumps(only), encoding="utf-8")
