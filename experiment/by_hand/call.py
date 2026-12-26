"""Calls one function in every way that its arguments suggest, and prints the numbers that it gives.

    python call.py case.json data.json

It prints one line of JSON, with a list of [data set, form, numbers or error]. The function is code of
a stranger: `run.sh` says where to run it, and it is not in your computer.
"""

import __future__

import ast
import contextlib
import dataclasses
import io
import itertools
import json
import re
import signal
import sys
import time
import types
import warnings

import numpy as np
import pandas as pd

warnings.simplefilter("ignore")
np.seterr(all="ignore")
START, case, DATA = time.time(), json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
METHOD = case["method"]

# What each word means, in order: the first that fits, wins
ROLES = {
    "kaplan_meier": [
        ("grid", r"grid|query|t_eval|eval_t|horizons|at_times|times_at"),
        ("horizon", r"horizon|max|cutoff|limit|(^|_)end$"),
        ("event", r"status|cens|indicator|flag|^is_|event_obs|observed$"),
        (
            "time",
            r"time|dur|^t\d?$|^ts$|tte|surv|month|week|day|year|(^|_)os(_|$)|pfs|follow|length|age|tenure|^lag$|lives",
        ),
        (
            "event",
            r"event|obs|dead|death|delta|^e$|^d$|^cs?$|fail|died|occur|relapse|churn|reached",
        ),
        ("group", r"group|arm|strat|label"),
    ],
    "logrank_test": [
        ("event", r"status|cens|indicator|flag|event_obs|observed"),
        ("time", r"time|dur|^t_?\w?$|tte|surv|month|week|day|year|(^|_)os(_|$)|pfs|follow"),
        (
            "event",
            r"event|status|cens|obs|dead|death|delta|^e_?\w?$|^d_?\w?$|^c_?\w?$|indicator|fail|died|occur|evt",
        ),
        ("group", r"group|arm|treat|trt|label|cohort|strat|cluster|^g$|mask|is_|high|class|assign"),
    ],
    "benjamini_hochberg": [
        ("m", r"^n$|^m$|n_tests|num_total|num_genes|total|n_hyp"),
        ("z", r"^zs?$|z_scores?|z_val"),
        ("p", r"^p$|^ps$|pval|p_val|pv|^p_|raw|significance|scores|values"),
        ("alpha", r"alpha|^q$|fdr|level|thresh|target|rate"),
    ],
    "random_effects": [
        ("r", r"^rs?$|r_values|corr"),
        ("var", r"var|^vi?s?$|sigma2|(^|_)v(_|$)|sampling_v"),
        ("weight", r"weight|^w$"),
        ("se", r"(^|_)ses?(_|$)|^sei$|std|stderr|error|sigma|^s$|^se"),
        ("low", r"low|lcl|lb"),
        ("high", r"upp|high|ucl|ub"),
        ("n", r"^n$|size|^ns$|n_total"),
        (
            "effect",
            r"effect|^yi?s?$|theta|est|beta|^es$|^d$|logor|log_or|^g$|mean|delta|hedges|coef|value|smd|^te$|^x$|log",
        ),
    ],
    "mantel_haenszel": [
        ("a", r"^(a|a_?i|a_?s|tp|exposed_cases?|n11|events_t|event_t)$"),
        ("b", r"^(b|b_?i|b_?s|exposed_controls?|exposed_noncases?|n12)$"),
        ("c", r"^(c|c_?i|c_?s|unexposed_cases?|n21|events_c)$"),
        ("d", r"^(d|d_?i|d_?s|unexposed_controls?|unexposed_noncases?|n22)$"),
        ("n1", r"^(n1|n_?t|n1i|n_exposed)$"),
        ("n2", r"^(n2|n_?c|n2i|n_unexposed)$"),
        ("tables", r"table|strat|data|stud|conting|array|counts|cells|^x$"),
    ],
    "icc_agreement": [
        ("long_s", r"subject|target|item|patient|sample_id|^ids?$"),
        ("long_r", r"^raters?$|judge|annotator|coder|reader"),
        (
            "x",
            r"^(x|x1|a|r1|rater_?1|rater_?a|test|score_?1|scores?_?a|y1|first|m1|v1|session_?1|day_?1|y_true)$",
        ),
        (
            "y",
            r"^(y|x2|b|r2|rater_?2|rater_?b|retest|score_?2|scores?_?b|y2|second|m2|v2|session_?2|day_?2|y_pred)$",
        ),
        ("ratings", r"rating|score|data|matrix|^x$|^m$|meas|value|arr|df|^y$|table|observ"),
    ],
    "ols_cluster": [
        ("names", r"names|nombres|labels_x"),
        ("sums", r"^sums?$|totals"),
        ("counts", r"counts|^sizes?$"),
        ("infl", r"infl|^if$|^psi$|centered"),
        ("xtxinv", r"xtx|bread|inv"),
        ("resid", r"resid|^e$|^u$|err|uhat|u_hat|eps|^r$|e_hat"),
        ("beta", r"beta|coef|param|theta"),
        (
            "cluster",
            r"cluster|group|^g$|(^|_)p?ids?$|firm|^cl?$|unit|block|^days?$|dates|games|codes",
        ),
        ("X", r"^x\w?$|x_?mat|design|exog|regress|features|^z$|covar"),
        ("y", r"^y\w?$|outcome|endog|target|dep|response"),
        ("k", r"^k$|n_params|p$"),
        ("n", r"^n$|nobs"),
        ("scores", r"scores?$|psi|influence|moments?$"),
    ],
    "mack_chain_ladder": [
        ("triangle", r"tri|data|claims|cum|loss|paid|incur|^c$|^x$|df|matrix|incr")
    ],
}
ORDERS = {
    "kaplan_meier": [("time", "event"), ("event", "time")],
    "logrank_test": [
        ("time", "event", "group"),
        ("time", "group", "event"),
        ("t1", "e1", "t2", "e2"),
        ("t1", "t2", "e1", "e2"),
        ("t1", "t2"),
    ],
    "benjamini_hochberg": [("p",), ("p", "alpha")],
    "random_effects": [
        ("effect", "var"),
        ("effect", "se"),
        ("effect", "low", "high"),
        ("r", "nr"),
        ("effects", "vars"),
        ("effects", "ses"),
        ("ratio", "ratio low", "ratio high"),
    ],
    "mantel_haenszel": [("tables",), ("a", "b", "c", "d"), ("a", "n1", "c", "n2")],
    "icc_agreement": [
        ("ratings",),
        ("x", "y"),
        ("long_v", "long_s"),
        ("long_s", "long_v"),
        ("long_s", "long_r", "long_v"),
        ("long_v", "long_s", "long_r"),
    ],
    "ols_cluster": [
        ("X", "y", "cluster"),
        ("y", "X", "cluster"),
        ("X", "resid", "cluster"),
        ("X", "resid", "cluster", "xtxinv"),
        ("X", "y", "beta", "cluster"),
        ("X", "y", "cluster", "beta"),
        ("xtxinv", "X", "resid", "cluster"),
        ("resid", "X", "cluster"),
        ("y", "cluster"),
        ("cluster", "y"),
        ("scores", "cluster"),
        ("infl", "cluster"),
        ("sums", "counts"),
    ],
    "mack_chain_ladder": [("triangle",)],
}
LONG = {
    "icc_agreement": [
        ("long_r", r"rater|judge|annotator|coder|reader|method|session"),
        ("long_s", r"subject|target|item|patient|ids?$|group|cluster|unit|school|cell"),
        ("long_v", r"value|score|rating|metric|outcome|^y$|resp|meas|col|var|^x$|data"),
    ],
    "mantel_haenszel": [
        ("ind_s", r"strat|match|group|dept|site|block|level|tier"),
        ("ind_y", r"^y$|outcome|case|event|resp|flag|disease|correct|label|success"),
        ("ind_x", r"^x$|expos|treat|focal|^a$|gf|arm|group"),
    ],
    "kaplan_meier": [r for r in ROLES["kaplan_meier"] if r[0] in ("time", "event")],
    "logrank_test": ROLES["logrank_test"],
    "ols_cluster": [
        ("cluster", r"cluster|group|^g$|ids?$|firm|unit"),
        ("y", r"^y|outcome|dep|value|metric|col"),
    ],
    "random_effects": [
        ("se", r"se|std|err"),
        ("var", r"var|^v"),
        ("effect", r"eff|est|^y|beta|theta|mean|smd|^d$|^g$"),
    ],
    "benjamini_hochberg": [("p", r"p|col")],
}
CONTAINER = r"^(df|data|dataframe|dataset|records?|subjects?|patients?|samples?|rows?|observations?|cohort|studies|study_data|strata|entries|items|results|tables?|frame|groups?|arms?|inputs?|effects|trials|obs|cases|points|estimates|panel)$"
COLUMN = r"(_col|_column|_name|_key|_field|col|column)$"


def clean(part):
    """A piece of the module, without the words that need something that is not here."""
    return compile(
        part, "found", "exec", flags=__future__.annotations.compiler_flag, dont_inherit=True
    )


def module():
    m = types.ModuleType("found")
    sys.modules["found"] = m
    m.__dict__.update({"np": np, "pd": pd, "numpy": np, "pandas": pd})
    for part in case["parts"]:
        with contextlib.suppress(BaseException):
            exec(clean(part), m.__dict__)
    return m


def finite(values):
    return [None if not np.isfinite(v) else float(f"{v:.10g}") for v in values]


def leaves(x, path="", depth=0, found=None):
    """Every number of the result, with the place where it is."""
    found = [] if found is None else found
    if depth > 6 or len(found) > 140 or x is None:
        return found
    if isinstance(x, (bool, int, float, np.number, np.bool_)):
        found.append([path, finite([float(x)])])
    elif isinstance(x, str):
        n = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", x)[:20]
        if n and len(x) < 400:
            found.append([path + "#", finite(map(float, n))])
    elif isinstance(x, np.ndarray):
        if x.dtype == object:
            leaves(x.tolist(), path, depth + 1, found)
        elif x.dtype.names:
            for n in x.dtype.names:
                leaves(x[n], f"{path}.{n}", depth + 1, found)
        elif np.issubdtype(x.dtype, np.number) or x.dtype == bool:
            found.append(
                [
                    path + ("" if x.ndim < 2 else f"[{'x'.join(map(str, x.shape))}]"),
                    finite(np.ravel(x).astype(float)[:420]),
                ]
            )
            if x.ndim == 2 and x.shape[1] < 9:
                for j in range(x.shape[1]):
                    found.append([f"{path}[:,{j}]", finite(x[:, j].astype(float)[:200])])
    elif isinstance(x, (pd.DataFrame,)):
        leaves(x.index.to_numpy(), path + ".index", depth + 1, found)
        for c in list(x.columns)[:30]:
            leaves(x[c].to_numpy(), f"{path}.{c}", depth + 1, found)
    elif isinstance(x, (pd.Series, pd.Index)):
        leaves(np.asarray(x), path, depth + 1, found)
        if isinstance(x, pd.Series):
            leaves(x.index.to_numpy(), path + ".index", depth + 1, found)
    elif isinstance(x, dict):
        keys = list(x)
        if keys and all(isinstance(k, (int, float, np.number)) for k in keys):
            leaves(keys, path + ".keys", depth + 1, found)
            leaves(list(x.values()), path + ".values", depth + 1, found)
        else:
            if keys and all(isinstance(v, (int, float, np.number, np.bool_)) for v in x.values()):
                found.append([path + ".all", finite(map(float, x.values()))])
            for k in keys[:60]:
                leaves(x[k], f"{path}.{k}", depth + 1, found)
    elif isinstance(x, (list, tuple, set, frozenset)) and not hasattr(x, "_fields"):
        x = list(x)
        if x and all(isinstance(v, (bool, int, float, np.number, np.bool_, type(None))) for v in x):
            found.append([path, finite([np.nan if v is None else float(v) for v in x[:420]])])
        elif x and all(
            isinstance(v, (list, tuple))
            and not hasattr(v, "_fields")
            and v
            and all(isinstance(u, (bool, int, float, np.number, np.bool_, type(None))) for u in v)
            for v in x
        ):
            table = [[np.nan if u is None else float(u) for u in v] for v in x]
            for i, v in enumerate(table[:12]):
                found.append([f"{path}[{i}]", finite(v[:420])])
            if len({len(v) for v in table}) == 1 and len(table[0]) < 12:
                for j in range(len(table[0])):
                    found.append([f"{path}[:,{j}]", finite([v[j] for v in table[:420]])])
        else:
            rows = [fields(v) for v in x]
            if x and all(r and set(r) == set(rows[0]) for r in rows):
                for k in rows[0]:
                    leaves([r[k] for r in rows], f"{path}[].{k}", depth + 1, found)
            else:
                for i, v in enumerate(x[:40]):
                    leaves(v, f"{path}[{i}]", depth + 1, found)
    elif isinstance(x, types.GeneratorType):
        leaves(list(itertools.islice(x, 400)), path, depth + 1, found)
    elif callable(x) and not hasattr(x, "__dict__") or isinstance(x, types.FunctionType):
        if METHOD == "kaplan_meier":
            for at in (6, 7, 10, 13, 16, 22, 23), np.array([6, 7, 10, 13, 16, 22, 23.0]):
                with contextlib.suppress(Exception):
                    leaves(
                        [x(t) for t in at] if isinstance(at, tuple) else x(at),
                        path + "()",
                        depth + 1,
                        found,
                    )
                    break
    else:
        for k, v in list(fields(x).items())[:60]:
            leaves(v, f"{path}.{k}", depth + 1, found)
    return found


def fields(x):
    if isinstance(x, dict):
        return x
    if hasattr(x, "_asdict"):
        return x._asdict()
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {f.name: getattr(x, f.name, None) for f in dataclasses.fields(x)}
    if (
        isinstance(x, (tuple, list))
        and x
        and all(isinstance(v, (bool, int, float, np.number, np.bool_, str)) for v in x)
    ):
        return dict(enumerate(x))
    if isinstance(
        x, (int, float, str, np.ndarray, np.number, bool, type(None), type, types.FunctionType)
    ):
        return {}
    d = dict(getattr(x, "__dict__", {}))
    for s in getattr(type(x), "__slots__", ()) or ():
        with contextlib.suppress(Exception):
            d[s] = getattr(x, s)
    return d


def role(word):
    word = str(word).lower()
    for r, pattern in ROLES[METHOD]:
        if re.search(pattern, word):
            return r
    return None


def said():
    """Names of columns, keys and attributes that the function uses."""
    texts, points = [], []
    for part in case["parts"]:
        with contextlib.suppress(SyntaxError):
            for n in ast.walk(ast.parse(part)):
                if (
                    isinstance(n, ast.Constant)
                    and isinstance(n.value, str)
                    and re.fullmatch(r"[A-Za-z][\w .\-]{0,40}", n.value)
                ):
                    texts.append(n.value)
                elif isinstance(n, ast.Attribute):
                    points.append(n.attr)
    return list(dict.fromkeys(texts)), list(dict.fromkeys(points))


TEXTS, POINTS = said()
KINDS = {
    "array": lambda v: np.array(v),
    "list": lambda v: np.array(v).tolist(),
    "series": lambda v: pd.Series(np.array(v)),
}


def as_kind(kind, v):
    if isinstance(v, (int, float, str)):
        return v
    a = np.array(v, dtype=float) if not isinstance(v[0], str) else np.array(v)
    if a.ndim > 2 and kind == "series":
        return [x for x in a]
    if a.ndim == 2 and kind == "series":
        return pd.DataFrame(a)
    return KINDS[kind](
        a.astype(int)
        if a.dtype == float and np.isfinite(a).all() and (a == a.astype(int)).all()
        else a
    )


def rows(d, names):
    """The data as columns, with every name that the function may look for."""
    size = max(
        (len(v) for v in d.values() if not isinstance(v, (int, float, str)) and np.ndim(v) == 1),
        default=0,
    )
    out = {}
    for name in names:
        r = role(name)
        v = d.get(r)
        if (
            v is not None
            and not isinstance(v, (int, float, str))
            and np.ndim(v) == 1
            and len(v) == size
        ):
            v = np.array(v)
            out[name] = 1 - v if r == "event" and re.search(CENSORED, str(name).lower()) else v
    return out


CENSORED = r"cens|^cs?$|^c_?[12ab]$|is_open|still"
WHOLE = {
    "kaplan_meier": ("time", "event"),
    "logrank_test": ("time", "event", "group"),
    "random_effects": ("effect", "var", "se"),
    "mantel_haenszel": ("a", "b", "c", "d", "n1", "n2"),
    "benjamini_hochberg": ("p",),
    "icc_agreement": ("long_s", "long_r", "long_v"),
    "ols_cluster": ("y", "cluster"),
}


def containers(d):
    """One argument with everything: a table, a list of records, of objects or of pairs."""
    d = {
        k: v
        for k, v in d.items()
        if k in WHOLE.get(METHOD, ())
        or k not in ("t1", "e1", "t2", "e2", "sums", "counts", "infl", "names")
    }
    columns = rows(
        {k: d[k] for k in WHOLE.get(METHOD, d) if k in d}, TEXTS + list(WHOLE.get(METHOD, d))
    )
    if columns:
        yield "frame", pd.DataFrame(columns)
        if METHOD in ("kaplan_meier", "logrank_test"):
            yield "frame, truth", pd.DataFrame(
                {k: v == 1 if role(k) == "event" else v for k, v in columns.items()}
            )
        yield "records", [
            dict(zip(columns, (x.item() if hasattr(x, "item") else x for x in line)))
            for line in zip(*columns.values())
        ]
        yield "columns", {k: v for k, v in columns.items()}
        yield "columns, lists", {k: v.tolist() for k, v in columns.items()}
    dots = rows({k: d[k] for k in WHOLE.get(METHOD, d) if k in d}, POINTS)
    if dots:
        yield "objects", [
            types.SimpleNamespace(**dict(zip(dots, line))) for line in zip(*dots.values())
        ]
        yield "object", types.SimpleNamespace(**dots)
    main = {
        "kaplan_meier": ("time", "event"),
        "logrank_test": ("time", "event", "group"),
        "random_effects": ("effect", "var"),
        "mantel_haenszel": ("a", "b", "c", "d"),
    }.get(METHOD)
    if main and all(k in d for k in main):
        lines = [tuple(x.item() for x in line) for line in zip(*(np.array(d[k]) for k in main))]
        yield "tuples", lines
        yield "lines", np.array(lines, dtype=float)
        if METHOD == "kaplan_meier":
            yield "tuples, truth", [(a, b == 1) for a, b in lines]
            yield "tuples turned", [(b, a) for a, b in lines]
        if METHOD == "random_effects":
            yield "dict of pairs", {f"s{i}": x for i, x in enumerate(lines)}
        if METHOD == "mantel_haenszel":
            yield "dict of tuples", {f"s{i}": x for i, x in enumerate(lines)}
            yield "with totals", [
                tuple(x.item() for x in line)
                for line in zip(*(np.array(d[k]) for k in ("a", "n1", "c", "n2")))
            ]
            yield "by columns", [(a, c, b, e) for a, b, c, e in lines]
            yield "named tuples", [(f"s{i}", *x) for i, x in enumerate(lines)]
            yield "dict of dicts", {f"s{i}": dict(zip("abcd", x)) for i, x in enumerate(lines)}
    if METHOD == "random_effects":
        yield "tuples se", [
            tuple(x.item() for x in line) for line in zip(np.array(d["effect"]), np.array(d["se"]))
        ]
    if METHOD == "benjamini_hochberg":
        yield "dict", {f"h{i}": float(p) for i, p in enumerate(d["p"])}
        yield "named", [(f"h{i}", float(p)) for i, p in enumerate(d["p"])]
    if METHOD == "mantel_haenszel":
        t = np.array(d["tables"])
        yield "tables", t
        yield "tables, decimals", t.astype(float)
        yield "list of tables", [x for x in t]
        yield "lists", t.tolist()
        yield "last axis", np.moveaxis(t, 0, -1)
        yield "dict", {f"s{i}": x for i, x in enumerate(t)}
    if METHOD == "icc_agreement":
        t = np.array(d["ratings"], dtype=float)
        yield "matrix", t
        yield "matrix frame", pd.DataFrame(t, columns=list("wxyz")[: t.shape[1]])
        yield "lists", t.tolist()
        yield "raters first", t.T
        yield "raters first, lists", t.T.tolist()
        yield "dict of raters", {f"r{j}": t[:, j] for j in range(t.shape[1])}
        yield "dict of subjects", {f"s{i}": r.tolist() for i, r in enumerate(t)}
        yield "groups", [r for r in t]
        if t.shape[1] == 2:
            yield "pairs", [(float(a), float(b)) for a, b in t]
    if METHOD == "ols_cluster" and "y" in d:
        y, g = np.array(d["y"]), np.array(d["cluster"])
        boxes = {int(j): y[g == j] for j in np.unique(g)}
        yield "dict of clusters", {str(k): v.tolist() for k, v in boxes.items()}
        yield "list of clusters", [v.tolist() for v in boxes.values()]
        yield "arrays by cluster", list(boxes.values())
    if METHOD == "mack_chain_ladder":
        t = np.array(d["triangle"], dtype=float)
        jag = [[float(v) for v in r if np.isfinite(v)] for r in t]
        yield "nan", t
        yield "frame", pd.DataFrame(t, index=range(2001, 2011), columns=range(1, 11))
        yield "frame, zeros", pd.DataFrame(t, index=range(2001, 2011), columns=range(1, 11)).fillna(
            0
        )
        yield "jagged", jag
        yield "none", [[None if not np.isfinite(v) else float(v) for v in r] for r in t]
        yield "zeros", np.nan_to_num(t)
        yield "dict of lists", {2001 + i: r for i, r in enumerate(jag)}
        yield "dict of lists, none", {
            str(2001 + i): [None if not np.isfinite(v) else float(v) for v in r]
            for i, r in enumerate(t)
        }
        yield "dict of dicts", {
            2001 + i: {j + 1: v for j, v in enumerate(r)} for i, r in enumerate(jag)
        }
        yield "dict of dicts from 0", {
            2001 + i: {j: v for j, v in enumerate(r)} for i, r in enumerate(jag)
        }
        steps = np.diff(np.concatenate([np.zeros((10, 1)), t], axis=1), axis=1)
        yield "increments nan", steps
        yield "increments zeros", np.nan_to_num(steps)
        yield "increments jagged", [[float(v) for v in r if np.isfinite(v)] for r in steps]
        yield "increments frame", pd.DataFrame(steps, index=range(2001, 2011), columns=range(1, 11))


def group_forms(d):
    """For the log-rank test: each arm in its own box."""
    one, two = (d["t1"], d["e1"]), (d["t2"], d["e2"])
    for kind in ("array", "list", "truth"):
        a, b = [
            (
                (as_kind("array", x[0]), np.array(x[1]) == 1)
                if kind == "truth"
                else tuple(as_kind(kind, v) for v in x)
            )
            for x in (one, two)
        ]
        yield f"two pairs {kind}", (a, b), "two"
        yield f"dict of pairs {kind}", {"A": a, "B": b}, "one"
        yield f"list of pairs {kind}", [a, b], "one"
        yield f"dict of dicts {kind}", {
            n: {
                w: (x[0] if role(w) == "time" else x[1])
                for w in TEXTS + ["time", "event", "times", "events", "durations"]
                if role(w) in ("time", "event")
            }
            for n, x in (("A", a), ("B", b))
        }, "one"
    late = [(as_kind("array", x[0]), 1 - np.array(x[1])) for x in (one, two)]
    if any(
        re.search(CENSORED, w.lower()) or "cens" in w.lower()
        for w in TEXTS + POINTS + [case["doc"]]
    ):
        yield "two pairs, censored", tuple(late), "two"
        yield "list of pairs, censored", late, "one"
        yield "dict of pairs, censored", {"A": late[0], "B": late[1]}, "one"
    pairs = [[(float(t), int(e)) for t, e in zip(*x)] for x in (one, two)]
    yield "two lists of tuples", tuple(pairs), "two"
    yield "dict of lists of tuples", {"A": pairs[0], "B": pairs[1]}, "one"
    yield "list of lists of tuples", pairs, "one"
    boxes, objects = [], []
    for x in (one, two):
        c = rows({"time": x[0], "event": x[1]}, TEXTS + ["time", "event"])
        boxes.append(pd.DataFrame(c))
        p = rows({"time": x[0], "event": x[1]}, POINTS)
        objects.append(
            [types.SimpleNamespace(**dict(zip(p, line))) for line in zip(*p.values())] if p else []
        )
    yield "two frames", tuple(boxes), "two"
    yield "dict of frames", {"A": boxes[0], "B": boxes[1]}, "one"
    yield "two lists of records", tuple(b.to_dict("records") for b in boxes), "two"
    yield "dict of lists of records", {
        "A": boxes[0].to_dict("records"),
        "B": boxes[1].to_dict("records"),
    }, "one"
    if objects[0]:
        yield "two lists of objects", tuple(objects), "two"
        yield "dict of lists of objects", {"A": objects[0], "B": objects[1]}, "one"


# What a function may ask for besides the data
FILL = [
    (r"^rng$|random_state|generator", lambda: np.random.default_rng(0)),
    (r"seed", lambda: 0),
    (r"conf|ci_?level", lambda: 0.95),
    (r"^alpha$|^q$|(^|_)level$|sig", lambda: 0.05),
    (r"boot|iter|draws|resampl|perm|^b$|reps", lambda: 200),
    (r"min_", lambda: 1),
    (r"^eps|tol", lambda: 1e-9),
    (r"label|title|^name$|unit$|kind$", lambda: "x"),
]


def fill(name):
    return next((make() for pattern, make in FILL if re.search(pattern, name.lower())), None)


def roles(params, d):
    """A role for each argument; when two ask for the same, the pair of columns or of arms."""
    given = {p["name"]: role(p["name"]) for p in params}
    twice = [r for r in set(given.values()) if r and list(given.values()).count(r) == 2]
    for r in twice:
        first, second = [n for n, v in given.items() if v == r]
        pair = {
            "time": ("t1", "t2"),
            "event": ("e1", "e2"),
            "x": ("x", "y"),
            "y": ("x", "y"),
            "ratings": ("x", "y"),
        }.get(r)
        if METHOD == "kaplan_meier" and r == "time":
            pair = ("time", "at")
        if pair and all(p in d for p in pair):
            given[first], given[second] = pair
    return given


def value(kind, d, name, r):
    v = d[r]
    if r in ("event", "e1", "e2") and re.search(CENSORED, name.lower()):
        v = 1 - np.array(v)
    if kind == "truth":
        if r in ("event", "e1", "e2", "group"):
            return np.array(v) == 1
        kind = "array"
    return as_kind(kind, v)


def by_name(d, params, data, extra):
    given = roles(
        data
        + [
            p
            for p in params
            if p["default"] is not None
            and role(p["name"]) in ("group", "alpha", "cluster", "beta", "event", "se", "m")
            and not re.search(COLUMN, p["name"].lower())
        ],
        d,
    )
    lost = [n for n, r in given.items() if r not in d and n not in extra]
    fills = {n: fill(n) for n in lost}
    if not given or any(v is None for v in fills.values()):
        return
    given = {n: r for n, r in given.items() if n not in fills and n not in extra}
    if not given or len(set(given.values())) != len(given):
        return
    for kind in ("array", "list", "series", "truth"):
        if kind == "truth" and METHOD not in ("kaplan_meier", "logrank_test"):
            continue
        call = {n: value(kind, d, n, r) for n, r in given.items()}
        yield f"names {kind}" + (" at 10" if "at" in given.values() else ""), (), {
            **extra,
            **fills,
            **call,
        }
        if METHOD == "logrank_test" and "group" in given.values():
            g = [n for n, r in given.items() if r == "group"][0]
            words = np.array(["a", "b"])[np.array(d["group"], int)]
            yield f"names {kind}, words", (), {
                **extra,
                **fills,
                **call,
                g: (
                    pd.Series(words)
                    if kind == "series"
                    else words.tolist() if kind == "list" else words
                ),
            }
        if METHOD == "ols_cluster" and "cluster" in given.values():
            g = [n for n, r in given.items() if r == "cluster"][0]
            words = np.array([f"g{j}" for j in d["cluster"]])
            yield f"names {kind}, words", (), {
                **extra,
                **fills,
                **call,
                g: (
                    pd.Series(words)
                    if kind == "series"
                    else words.tolist() if kind == "list" else words
                ),
            }


def by_order(d, params, data, extra):
    ask = [
        p
        for p in data
        if role(p["name"]) in d or fill(p["name"]) is None or role(p["name"]) is None
    ]
    fills = {p["name"]: fill(p["name"]) for p in data if p not in ask}
    for order in ORDERS[METHOD]:
        if len(order) == len(ask) and all(o in d for o in order):
            for kind in ("array", "list", "truth"):
                if kind == "truth" and METHOD not in ("kaplan_meier", "logrank_test"):
                    continue
                call = {p["name"]: value(kind, d, p["name"], o) for p, o in zip(ask, order)}
                yield f"{'-'.join(order)} {kind}", (), {**extra, **fills, **call}


def by_table(d, params, data, extra):
    """A table and the names of its columns."""
    names = [p for p in params if p["default"] is None and p is not data[0]] if data else []
    if (
        not names
        or not re.search(CONTAINER, data[0]["name"].lower())
        and "frame" not in data[0]["type"].lower()
    ):
        return
    used, columns = set(), {}
    for p in names:
        word = re.sub(COLUMN, "", p["name"].lower()) or p["name"].lower()
        r = next(
            (
                r
                for r, pattern in LONG.get(METHOD, []) + ROLES[METHOD]
                if r in d and r not in used and np.ndim(d[r]) == 1 and re.search(pattern, word)
            ),
            None,
        )
        if r is None and METHOD == "icc_agreement":
            r = next((r for r in ("x", "y") if r not in used), None)
        if r is None:
            return
        used.add(r)
        columns[p["name"]] = np.array(d[r])
    if len({len(v) for v in columns.values()}) == 1:
        yield "table and its columns", (
            pd.DataFrame(columns),
            *[p["name"] for p in names if not p.get("only")],
        ), {p["name"]: p["name"] for p in names if p.get("only")}


def by_line(d, params, data, extra):
    if (METHOD in LONG and "ind_x" in d or "long_v" in d) and len(data) > 1:
        names = {
            p["name"]: next(
                (r for r, pattern in LONG[METHOD] if re.search(pattern, p["name"].lower())), None
            )
            for p in data
        }
        if all(names.values()) and len(set(names.values())) == len(names):
            for kind in ("array", "list", "series"):
                yield f"one line per person {kind}", (), {
                    **extra,
                    **{n: as_kind(kind, d[r]) for n, r in names.items()},
                }


def by_group(d, params, data, extra):
    if METHOD == "logrank_test":
        for name, box, how in group_forms(d):
            if how == "two" and len(data) == 2:
                yield name, tuple(box), extra
            elif how == "one" and len(data) == 1:
                yield name, (box,), extra


def by_box(d, params, data, extra):
    if not data:
        return
    first = data[0]
    if (
        len(data) == 1
        or re.search(CONTAINER, first["name"].lower())
        or re.search(r"frame|list|dict|sequence|iterable", first["type"].lower())
    ):
        rest = {
            p["name"]: (
                value("list", d, p["name"], role(p["name"]))
                if role(p["name"]) in d
                else fill(p["name"])
            )
            for p in data[1:]
        }
        for name, box in containers(d):
            yield name, (box,), {**extra, **rest}


def safe(steps):
    while True:
        try:
            step = next(steps)
        except StopIteration:
            return
        except Exception as e:
            FAULTS.append(f"{type(e).__name__}: {e}"[:200])
            return
        yield step


FAULTS = []


def forms(d):
    params = [p for p in case["params"] if p["name"] not in ("self", "cls")]
    must = [p for p in params if p["default"] is None]
    extra = {
        p["name"]: role(re.sub(COLUMN, "", p["name"].lower())) or "x"
        for p in must
        if re.search(COLUMN, p["name"].lower())
    }  # the names of the columns, when they have to be given
    data = [p for p in must if p["name"] not in extra]
    for way in (by_table, by_group, by_name, by_order, by_line, by_box):
        yield from safe(way(d, params, data, extra))


class Late(Exception):
    pass


def ring(*_):
    raise Late()


def main():
    signal.signal(signal.SIGALRM, ring)
    out = []
    try:
        signal.alarm(20)
        f = getattr(module(), case["name"])
        signal.alarm(0)
    except BaseException as e:
        print(json.dumps([["", "define", {"error": f"{type(e).__name__}: {e}"[:200]}]]))
        return
    for name, d in DATA[METHOD].items():
        for form, args, kwargs in itertools.islice(forms(d), 90):
            if time.time() - START > 60:
                break
            try:
                signal.alarm(6)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(
                    io.StringIO()
                ):
                    got = leaves(f(*args, **kwargs))
                signal.alarm(0)
                out.append([name, form, got])
            except BaseException as e:
                signal.alarm(0)
                out.append([name, form, {"error": f"{type(e).__name__}: {e}"[:160]}])
    out += [["", "faults", {"error": f}] for f in FAULTS]
    print(json.dumps(out))


main()
