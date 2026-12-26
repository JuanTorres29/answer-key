"""From the text of each file to the functions that can be tried. It only parses; nothing is run.

    python -m experiment.by_hand.extract      # reads files.json and raw/, writes cases.json

A function counts if its name fits the method, its text talks about it, and it does the calculation
itself. Two that differ only in their comments are one. Each goes with what it uses of its own file,
and those that need another file of their repository stay out.
"""

import ast
import collections
import copy
import hashlib
import json
import pathlib
import re
import textwrap
import warnings

warnings.simplefilter("ignore")
WORK = pathlib.Path(__file__).resolve().parents[2] / ".cache" / "by_hand"

FITS = {
    "benjamini_hochberg": r"benjamini|hochberg|(^|_)bh(_|$)|(^|_)fdr(_|$)",
    "kaplan_meier": r"kaplan|(^|_)km(_|$)",
    "logrank_test": r"log_?rank",
    "random_effects": r"dersimonian|random_?effects?(_|$)|(^|_)dl(_|$)",
    "mantel_haenszel": r"mantel|haenszel|(^|_)cmh(_|$)",
    "icc_agreement": r"(^|_)icc|intraclass",
    "ols_cluster": r"cluster\w*(se|ses|robust|vcov|cov|error|errors|ols|variance)(_|$)|(^|_)(robust|ols|crve|cr[0-3])\w*cluster",
    "mack_chain_ladder": r"chain_?ladder|(^|_)mack(_|$)",
}
# and what its text has to talk about, because km is also a kilometer
ABOUT = {
    "benjamini_hochberg": r"benjamini|hochberg|fdr|p_?-?val|false discovery",
    "kaplan_meier": r"kaplan|surviv|censor",
    "logrank_test": r"log_?-? ?rank|surviv|censor",
    "random_effects": r"dersimonian|laird|tau|heterogene|meta-?_? ?analy",
    "mantel_haenszel": r"mantel|haenszel",
    "icc_agreement": r"intra-?_? ?class|rater|reliab|mean square|anova|ms_?[bwrec]|between",
    "ols_cluster": r"meat|sandwich|score|resid|cluster",
    "mack_chain_ladder": r"develop|factor|ultimate|triangle|reserve",
}
NOT = r"^_*test|plot|print|format|render|draw|figure|report|yekutieli|simulat|generate|make_|load|save|route|endpoint|hommel|bonferroni|power|sample_size"
# They ask another package for the calculation
OTHERS = (
    r"lifelines|KaplanMeierFitter|sksurv|statsmodels|multipletests|fdrcorrection|false_discovery_control|pingouin|scikit_posthocs|chainladder|rpy2|metafor|PythonMeta"
    r"|pymare|linearmodels|pyfixest|\bfixest\b|stats\.logrank|stats\.ecdf|\becdf\(|StratifiedTable|cov_type|combine_effects|r_inprocess|robjects|subprocess"
)
KNOWN = set(
    [
        "numpy",
        "scipy",
        "pandas",
        "math",
        "statistics",
        "typing",
        "dataclasses",
        "collections",
        "itertools",
        "functools",
        "warnings",
        "logging",
        "__future__",
        "enum",
        "abc",
        "random",
        "json",
        "re",
        "operator",
        "numbers",
        "copy",
        "sys",
        "os",
        "time",
        "bisect",
        "fractions",
        "decimal",
        "cmath",
        "pathlib",
        "types",
        "contextlib",
        "string",
        "textwrap",
        "inspect",
        "datetime",
    ]
)


def top(tree):
    """What each name of the module is, looking also inside `if` and `try`."""
    names, stack = {}, list(tree.body)
    while stack:
        node = stack.pop(0)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.setdefault(node.name, node)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                names.setdefault((a.asname or a.name).split(".")[0], node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in node.targets if isinstance(node, ast.Assign) else [node.target]:
                for n in ast.walk(t):
                    if isinstance(n, ast.Name):
                        names.setdefault(n.id, node)
        elif isinstance(node, (ast.If, ast.Try)):
            stack = (
                node.body
                + [x for h in getattr(node, "handlers", []) for x in h.body]
                + node.orelse
                + stack
            )
    return names


def closure(function, names):
    need, todo = {}, [function]
    while todo:
        node = todo.pop()
        if id(node) in need:
            continue
        need[id(node)] = node
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and n.id in names:
                todo.append(names[n.id])
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in names:
                todo.append(names[n.value])
    return sorted(need.values(), key=lambda n: n.lineno)


def piece(text, node):
    """The text of a definition; a class keeps the decorators that build it."""
    said = textwrap.dedent(ast.get_source_segment(text, node, padded=True) or "")
    if isinstance(node, ast.ClassDef):
        keep = [
            ast.unparse(d)
            for d in node.decorator_list
            if re.search(r"dataclass|total_ordering", ast.unparse(d))
        ]
        said = "".join("@" + k + chr(10) for k in keep) + said
    return said


def bare(function):
    """The function without its words, to tell the copies."""
    f = copy.deepcopy(function)
    f.decorator_list = []
    for n in ast.walk(f):
        if (
            isinstance(n, (ast.FunctionDef, ast.ClassDef))
            and n.body
            and isinstance(n.body[0], ast.Expr)
            and isinstance(n.body[0].value, ast.Constant)
        ):
            n.body = n.body[1:] or [ast.Pass()]
        if isinstance(n, ast.arg):
            n.annotation = None
        if isinstance(n, ast.FunctionDef):
            n.returns = None
    return hashlib.sha1(ast.dump(f).encode()).hexdigest()[:12]


def main():
    files = json.loads((WORK / "files.json").read_text(encoding="utf-8"))
    counts, seen, cases = collections.defaultdict(collections.Counter), {}, []
    for key, methods in files.items():
        raw = WORK / "raw" / (hashlib.sha1(key.encode()).hexdigest()[:16] + ".txt")
        if not raw.exists():
            continue
        text = raw.read_text(encoding="utf-8", errors="replace").lstrip("﻿")
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError):
            for m in methods:
                counts[m]["does not parse"] += 1
            continue
        names = top(tree)
        for method in FITS:
            for name, node in names.items():
                if (
                    not isinstance(node, ast.FunctionDef)
                    or node.name != name
                    or not re.search(FITS[method], name.lower())
                    or re.search(NOT, name.lower())
                ):
                    continue
                parts = closure(node, names)
                pieces = [piece(text, n) for n in parts]
                if not re.search(ABOUT[method], " ".join(pieces).lower()):
                    counts[method]["about something else"] += 1
                    continue
                counts[method]["functions"] += 1
                h = method + bare(node)
                if h in seen:
                    seen[h]["copies"] += 1
                    seen[h]["where"].append(key)
                    counts[method]["copies of another"] += 1
                    continue
                words = "\n".join(
                    ast.get_source_segment(text, n) or ""
                    for n in parts
                    if not isinstance(n, (ast.Import, ast.ImportFrom))
                )
                bring = {
                    (a.name if isinstance(n, ast.Import) else (n.module or ".")).split(".")[0]
                    for n in parts
                    if isinstance(n, (ast.Import, ast.ImportFrom))
                    for a in n.names
                }
                local = [n for n in ast.walk(node) if isinstance(n, (ast.Import, ast.ImportFrom))]
                bring |= {
                    (a.name if isinstance(n, ast.Import) else (n.module or ".")).split(".")[0]
                    for n in local
                    for a in n.names
                }
                a = node.args
                plain = a.posonlyargs + a.args
                gap = len(plain) - len(a.defaults)
                params = [
                    {
                        "name": p.arg,
                        "default": None if i < gap else ast.unparse(a.defaults[i - gap]),
                        "type": ast.unparse(p.annotation) if p.annotation else "",
                    }
                    for i, p in enumerate(plain)
                ]
                params += [
                    {
                        "name": p.arg,
                        "default": ast.unparse(d) if d is not None else None,
                        "type": ast.unparse(p.annotation) if p.annotation else "",
                        "only": True,
                    }
                    for p, d in zip(a.kwonlyargs, a.kw_defaults)
                ]
                case = {
                    "id": h[-12:],
                    "method": method,
                    "name": name,
                    "params": params,
                    "parts": pieces,
                    "where": [key],
                    "copies": 1,
                    "strange": sorted(bring - KNOWN),
                    "asks": bool(re.search(OTHERS, words + " ".join(bring))),
                    "lines": (node.end_lineno or 0) - node.lineno + 1,
                    "doc": (ast.get_docstring(node) or "")[:600],
                }
                seen[h] = case
                cases.append(case)
                counts[method][
                    (
                        "asks another package"
                        if case["asks"]
                        else "needs what is not here" if case["strange"] else "by hand"
                    )
                ] += 1
    (WORK / "cases.json").write_text(json.dumps(cases, indent=0), encoding="utf-8")
    for m, c in counts.items():
        print(m, dict(c))
    print(
        len(cases),
        "different functions;",
        sum(not c["asks"] and not c["strange"] for c in cases),
        "by hand",
    )
    print(
        collections.Counter(s for c in cases if not c["asks"] for s in c["strange"]).most_common(25)
    )


if __name__ == "__main__":
    main()
